"""Small, opt-in controls for local attachments and manual channel names."""
from datetime import datetime
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog, QListWidget, QListWidgetItem, QLineEdit, QMessageBox
from shell_ui import box, line, label, button, raw_sessions, ask
import notes
import meeting_links as files

SUPPORT="https://buymeacoffee.com/beratakin"


def sheet(parent,title):
    d=QDialog(parent)
    d.setWindowTitle(title)
    d.setMinimumWidth(465)
    v=box(d,margins=(20,18,20,18),spacing=12)
    label(v,title,"section")
    return d,v


def open_local(parent,path):
    if not path or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
        QMessageBox.information(parent,"Açılamadı","Dosya bulunamadı veya Windows bu tür için bir uygulama seçemedi.")
        return False
    return True


class Extras:
    def retention_hint(self,*_):
        active=self.state in ("starting","live","stopping","asr")
        keep=self.keep_requested if active else self.keep.isChecked()
        self.keep_hint.setText(("Ses bilgisayarda saklanacak" if keep else "Ses saklanmayacak")
                               if active else ("Açık · Bu kayıt için" if keep else "Kapalı · Ses saklanmayacak"))

    def update_links(self):
        show=self.state=="idle" and (self.stage!="capture" or bool(self.audio_id) or self.cleanup_pending)
        self.links_panel.setVisible(show)
        if not show:
            return
        available=files.tracks(self.audio_id)
        self.audio_status.setText(
            "Geçici dosyalar kalmış olabilir. Kayıtlarım’ı kontrol et." if self.cleanup_pending else
            "Ses kaydı mevcut" if available else "Kayıt dosyası bulunamadı" if self.audio_id
            else "Ses kaydı saklanmadı")
        self.audio_btn.setEnabled(bool(available))
        self.audio_btn.setToolTip("Mikrofon ve sistem kayıtlarını görüntüle" if available else self.audio_status.text())
        self.notes_btn.setEnabled(bool(self.mode))
        self.notes_btn.setToolTip("Notu geniş görünümde oku")
        directory=files.previous_folder(self.export_dir)
        location=directory or files.session_path(self.audio_id)
        self.folder_btn.setEnabled(bool(location))
        self.folder_btn.setToolTip(str(location) if location else "Bu toplantı için bağlı klasör yok.")

    def open_note(self):
        if not self.mode or self.state!="idle":
            return
        if self.stage=="choose":
            self.cancel_pick()
        self.rail.hide()
        self.editor.setFocus()

    def open_folder(self):
        if self.state=="idle":
            directory=files.previous_folder(self.export_dir) or files.session_path(self.audio_id)
            self.update_links()
            if directory:
                open_local(self,directory)

    def open_audio(self):
        if self.state!="idle":
            return
        self.update_links()
        if files.tracks(self.audio_id):
            self.audio_dialog(self.audio_id)

    def audio_dialog(self,session,parent=None):
        d,v=sheet(parent or self,"Kaydı aç")
        label(v,"Seçtiğin ses dosyası Windows’un varsayılan oynatıcısında açılır. Mikrofon ve sistem sesleri ayrı kaydedilir.","muted",True)
        def launch(channel):
            item=files.tracks(session).get(channel)
            if open_local(d,item):
                d.accept()
        available=files.tracks(session)
        for source in files.CHANNELS:
            name=self.aliases.get(source) if session==self.audio_id else ""
            text=source+("  ·  "+name if name else "")
            if source not in available:
                text+="  ·  Dosya yok"
            action=button(v,text,lambda key=source:launch(key),"border","play")
            action.setEnabled(source in available)
        row=line(v)
        folder=button(row,"Kayıt klasörünü aç",lambda:open_local(d,files.session_path(session)),"flat","folder")
        folder.setEnabled(bool(files.session_path(session)))
        row.addStretch()
        button(row,"Kapat",d.reject,"border")
        d.exec()
        self.update_links()

    def recordings(self):
        if self.state!="idle":
            return
        d,v=sheet(self,"Kayıtlarım")
        label(v,"Bu sürümün yerel ses dosyaları. Notu geçmişten kaldırmak sesi silmez. Beklenmedik kapanışlardan kalan dosyalar da burada görünebilir.","muted",True)
        listing=QListWidget()
        listing.setMinimumHeight(160)
        v.addWidget(listing)
        row=line(v)
        def selected():
            item=listing.currentItem()
            return item.data(Qt.UserRole) if item else ""
        def refresh():
            listing.clear()
            issue=False
            try:
                folders=sorted(raw_sessions(),reverse=True)
            except OSError:
                folders=[]
                issue=True
            for path in folders:
                if not files.session_key(path):
                    continue
                try:
                    title=datetime.strptime(path.name[:15],"%Y%m%d-%H%M%S").strftime("%d.%m.%Y    %H:%M:%S")
                except ValueError:
                    continue
                if self.audio_id==path.name:
                    title+="   ·   Açık toplantı"
                item=QListWidgetItem(title)
                item.setData(Qt.UserRole,path.name)
                listing.addItem(item)
            enabled=listing.count()>0
            if not enabled:
                listing.addItem("Kayıt klasörüne erişilemiyor." if issue else "Bu bilgisayarda kayıt bulunamadı.")
            listing.setCurrentRow(0)
            play.setEnabled(enabled)
            remove.setEnabled(enabled)
        def delete():
            key=selected()
            path=files.session_path(key)
            if path and ask(d,"Ses kaydını sil","Seçtiğin oturumun mikrofon ve sistem seslerini kalıcı olarak silmek istiyor musun? Toplantı notları korunur."):
                try:
                    notes.remove_session(path)
                except OSError:
                    QMessageBox.warning(d,"Silinemedi","Dosya kullanımda olabilir. Kayıt klasörünü kontrol et.")
                refresh()
                self.update_links()
        remove=button(row,"Seçili sesi sil",delete)
        row.addStretch()
        button(row,"Kapat",d.reject)
        play=button(row,"Kaydı aç",lambda:self.audio_dialog(selected(),d),"border","wave")
        refresh()
        d.exec()

    def name_sources(self):
        if self.stage!="note" or not self.original:
            return
        self.snapshot()
        d,v=sheet(self,"Konuşmacıları adlandır")
        label(v,"Her kaynağa tek bir ad verebilirsin. Uygulama sesleri kişilere ayırmaz. Birden fazla kişi aynı kanaldaysa grup adı kullan.","muted",True)
        fields={}
        for key in files.CHANNELS:
            if " · "+key+"**" not in self.original:
                continue
            row=line(v)
            label(row,key,"lead").setFixedWidth(104)
            edit=QLineEdit(self.aliases.get(key,""))
            edit.setMaxLength(32)
            edit.setPlaceholderText("Kendi adın" if key=="Mikrofon" else "Örn. Tasarım ekibi")
            fields[key]=edit
            row.addWidget(edit,1)
        label(v,"Adlar ayrıntılı notta ve tam dökümde görünür. Kısa özette yalnız saat gösterilir. İlk döküm korunur. Adı kaldırmak için alanı boş bırak.","muted",True)
        warning=label(v,"","muted",True)
        warning.hide()
        def validate():
            used=set()
            for key,edit in fields.items():
                name=edit.text().strip() or key
                if (not any(c.isalnum() for c in name) or any(not c.isalnum() and c not in " -.'’" for c in name)
                        or name.casefold() in used or any(name.casefold()==x.casefold() for x in files.CHANNELS if x!=key)):
                    warning.setText("Farklı adlar kullan. Harf, sayı, boşluk, kısa çizgi, kesme işareti ve nokta geçerli.")
                    warning.show()
                    return
                used.add(name.casefold())
            d.accept()
        row=line(v)
        row.addStretch()
        button(row,"Vazgeç",d.reject)
        button(row,"Uygula",validate,"main")
        if d.exec():
            result={key:" ".join(e.text().split()) for key,e in fields.items() if e.text().strip()}
            if result!=self.aliases:
                self.aliases=result
                self.mark()
                self.render_mode()
                self.info.setText("Kanal adları güncellendi. Geçmişte tutmak için Kaydet’e bas.")

    def support(self):
        if not QDesktopServices.openUrl(QUrl(SUPPORT)):
            QMessageBox.information(self,"Bağlantı açılamadı",SUPPORT)
