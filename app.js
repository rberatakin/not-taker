(() => {
  'use strict';
  const variants = {
    short: {label:'Kısa özet', sections:[
      ['Gündem',['Yeni üyelerin ilk hafta deneyimi ve destek talepleri.']],
      ['Kararlar',['Yardım bağlantısı kurulum ekranına taşınacak.']],
      ['Sonraki adımlar',['TASK']],
      ['Sorular',['İlk denemeye hangi kullanıcıları çağıracağız?']],
      ['Kişisel notlar',['Destek taleplerini tasarım ekibiyle paylaş.']]
    ]},
    detail: {label:'Ayrıntılı not', sections:[
      ['Katılımcılar',['Ece, Deniz']],
      ['Gündem',['Yeni üyelerin ilk hafta deneyimi ve destek talepleri.','Son beş testin üçünde yardım istendi; ilk kurulumda doğrulama adımını bulmak zor.']],
      ['Kararlar',['Yardım bağlantısı kurulum ekranına taşınacak.']],
      ['Sonraki adımlar',['TASK']],
      ['Öneriler',['İki farklı karşılama metni denenmesi önerildi.']],
      ['Sorular',['İlk denemeye hangi kullanıcıları çağıracağız?']],
      ['Kişisel notlar',['Destek taleplerini tasarım ekibiyle paylaş.']],
      ['Görüşülen konular',['Mobil sürüm için henüz karar verilmedi.','Sonraki görüşmede test sonuçları birlikte değerlendirilecek.']]
    ]},
    transcript: {label:'Tam döküm', lines:[
      ['00:02','Mikrofon','Bugün yeni üyelerin ilk hafta deneyimini ve destek taleplerini konuşuyoruz.'],
      ['00:11','Sistem','İlk kurulumda doğrulama adımını bulmak zor. Son beş testin üçünde yardım istendi.'],
      ['00:23','Mikrofon','Yardım bağlantısını kurulum ekranına taşımaya karar verdik.'],
      ['00:34','Sistem','Deniz cuma gününe kadar yeni taslağı hazırlayacak.'],
      ['00:44','Mikrofon','Mobil sürüm için henüz karar vermedik.'],
      ['00:52','Sistem','İlk denemeye hangi kullanıcıları çağıracağız?'],
      ['01:06','Mikrofon','Önerim iki farklı karşılama metni deneyelim.'],
      ['01:18','Sistem','Sonraki görüşmede test sonuçlarını birlikte inceleyelim.']
    ]}
  };
  const task = 'Deniz cuma gününe kadar yeni taslağı hazırlayacak.';
  const tabs = Array.from(document.querySelectorAll('.mode[data-mode]'));
  const panel = document.getElementById('demo-panel');
  const badge = document.getElementById('mode-badge');
  const feedback = document.getElementById('feedback');
  const manual = document.getElementById('manual-copy');
  const manualText = document.getElementById('manual-text');
  let current = 'short', taskDone = false;
  function element(tag, text, cls) {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }
  function taskElement() {
    const label = element('label', null, 'task-row');
    const input = element('input');
    input.type = 'checkbox';
    input.checked = taskDone;
    input.addEventListener('change', () => {
      taskDone = input.checked;
      feedback.textContent = taskDone ? 'Görev tamamlandı.' : 'Görev açık.';
      manual.hidden = true;
    });
    label.append(input, element('span', task));
    return label;
  }
  function render(mode) {
    if (!Object.prototype.hasOwnProperty.call(variants, mode)) return;
    current = mode;
    const data = variants[mode];
    tabs.forEach(tab => {
      const active = tab.dataset.mode === mode;
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
    });
    panel.setAttribute('aria-labelledby', 'tab-' + mode);
    badge.textContent = data.label;
    panel.replaceChildren();
    if (mode === 'transcript') {
      const list = element('ul', null, 'transcript');
      data.lines.forEach(([time, channel, text]) => {
        const row = element('li');
        const body = element('div');
        body.append(element('span', channel, 'channel'), document.createTextNode(text));
        row.append(element('time', time, 'time'), body);
        list.append(row);
      });
      panel.append(list);
    } else {
      data.sections.forEach(([heading, items]) => {
        const section = element('div', null, 'note-section');
        section.append(element('h4', heading));
        if (items[0] === 'TASK') section.append(taskElement());
        else {
          const list = element('ul');
          items.forEach(item => list.append(element('li',item)));
          section.append(list);
        }
        panel.append(section);
      });
    }
    feedback.textContent = '';
    manual.hidden = true;
  }
  function markdown() {
    const data = variants[current];
    const lines = ['# İlk hafta deneyimi — ' + data.label, '', '> Kurgusal Not Taker örneği. Gerçek ses kaydı veya otomatik çözümleme değildir.', ''];
    if (current === 'transcript') {
      lines.push('## Tam döküm','','' + data.lines.map(([time, channel,text]) => '- **'+time+' · '+channel+'** '+text).join('\n'));
    } else {
      data.sections.forEach(([heading, items]) => {
        lines.push('## '+heading, '');
        items.forEach(item => lines.push(item === 'TASK' ? '- ['+(taskDone?'x':' ')+'] '+task : '- '+item));
        lines.push('');
      });
    }
    return lines.join('\n')+'\n';
  }
  tabs.forEach((tab,index) => {
    tab.addEventListener('click', () => render(tab.dataset.mode));
    tab.addEventListener('keydown', event => {
      let next;
      if (event.key === 'ArrowDown' || event.key === 'ArrowRight') next=(index+1)%tabs.length;
      if (event.key === 'ArrowUp' || event.key === 'ArrowLeft') next=(index-1+tabs.length)%tabs.length;
      if (event.key === 'Home') next=0;
      if (event.key === 'End') next=tabs.length-1;
      if (next!==undefined) {
        event.preventDefault();
        tabs[next].focus();
        render(tabs[next].dataset.mode);
      }
    });
  });
  document.getElementById('copy').addEventListener('click', async () => {
    const content = markdown();
    manual.hidden = true;
    let copied = false;
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try { await navigator.clipboard.writeText(content); copied = true; } catch (_) {}
    }
    if (!copied) {
      const field=element('textarea');
      field.value=content;
      field.style.cssText='position:fixed;left:-10000px;top:0;width:1px;height:1px';
      field.setAttribute('readonly','');
      document.body.append(field);
      field.select();
      try { copied=document.execCommand('copy'); } catch (_) {}
      field.remove();
      document.getElementById('copy').focus();
    }
    if (copied) feedback.textContent='Markdown kopyalandı.';
    else {
      feedback.textContent='Elle kopyalayabilirsin.';
      manual.hidden=false;
      manualText.value=content;
      manualText.focus();
      manualText.select();
    }
  });
  document.getElementById('download').addEventListener('click', () => {
    const blob=new Blob([markdown()],{type:'text/markdown;charset=utf-8'});
    const url=URL.createObjectURL(blob);
    const anchor=element('a');
    anchor.href=url;
    anchor.download='not-taker-ornek-'+current+'.md';
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url),1000);
    feedback.textContent='Markdown dosyası hazır.';
    manual.hidden=true;
  });
  render('short');
})();
