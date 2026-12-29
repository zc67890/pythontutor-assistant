(() => {
  // Persist listeners across Streamlit reruns. Never embed student content here.
  const id = '__pythonTutorMobile';
  window[id]?.dispose();
  const events = new AbortController();
  const signal = events.signal;
  const root = document.documentElement;
  let expanded = document.querySelector('.code-expanded');
  let returnFocus = null;
  let baseline = innerHeight;
  let lastWidth = innerWidth;
  const viewport = window.visualViewport;
  const narrow = () => matchMedia('(max-width:768px), (max-width:980px) and (max-height:520px) and (pointer:coarse)').matches;
  const toolContainer = el => el.closest('.stVerticalBlock');
  const isInput = el => !!el?.matches('textarea,input:not([type=checkbox]):not([type=radio]),[contenteditable=true]');
  function editor(container) {
    const iframe = container.querySelector('iframe[title="streamlit_ace.streamlit_ace"]');
    if (iframe) {
      try {
        const node = iframe.contentDocument?.querySelector('.ace_editor');
        return {ace:node?.env?.editor, iframe, node};
      } catch (_) { return {}; }
    }
    return {area:container.querySelector('textarea')};
  }
  function layoutAce(container) {
    const {ace,iframe,node} = editor(container);
    if (!ace || !node) return;
    const full = container.classList.contains('code-expanded');
    const tools = container.querySelector('.code-tools');
    const height = full ? Math.max(100, container.clientHeight - (tools?.offsetHeight || 60) - 40) : 300;
    node.style.height = height + 'px';
    if (full) iframe.style.setProperty('height', height + 'px', 'important');
    else iframe.style.removeProperty('height');
    ace.resize(true);
  }
  // Ace runs in its own document. Apply only the local theme to the same-origin component.
  function themeAce(frame) {
    const doc = frame.contentDocument;
    if (!doc?.head || doc.getElementById('tutor-radix')) return;
    const palette = getComputedStyle(root);
    const names = ['mauve-1','mauve-3','mauve-8','mauve-11','mauve-12','violet-4',
                   'violet-5','violet-7','violet-11','tomato-11','jade-11','orange-12'];
    const style=doc.createElement('style');
    style.id='tutor-radix';
    style.textContent=':root{'+names.map(k=>'--'+k+':'+palette.getPropertyValue('--'+k)).join(';')+'}'+`
      .ace_editor.ace-github,.ace-github .ace_scroller{background:var(--mauve-1);color:var(--mauve-12)}
      .ace_editor .ace_text-input{font-size:16px!important}
      .ace_editor.ace-github .ace_gutter{background:var(--mauve-3);color:var(--mauve-11)}
      .ace_editor.ace-github .ace_marker-layer .ace_active-line,.ace_editor.ace-github .ace_gutter-active-line{background:var(--violet-4)}
      .ace_editor.ace-github .ace_marker-layer .ace_selection{background:var(--violet-7)}
      .ace_editor.ace-github .ace_print-margin{background:var(--mauve-3)}
      .ace_editor.ace-github .ace_cursor{color:var(--mauve-12)}
      .ace_editor.ace-github .ace_line span{color:var(--mauve-12)}
      .ace_editor.ace-github .ace_line :is(.ace_keyword,.ace_storage,.ace_support){color:var(--violet-11)}
      .ace_editor.ace-github .ace_line .ace_string{color:var(--jade-11)}
      .ace_editor.ace-github .ace_line :is(.ace_constant,.ace_numeric){color:var(--orange-12)}
      .ace_editor.ace-github .ace_line .ace_comment{color:var(--mauve-11)}
      .ace_editor.ace-github .ace_line .ace_invalid{color:var(--tomato-11)}
      .MuiPaper-root{box-shadow:none!important;border-radius:8px!important}`;
    doc.head.append(style);
  }
  const aceSelector = 'iframe[title="streamlit_ace.streamlit_ace"]';
  document.addEventListener('load',e=>{
    if(e.target.matches?.(aceSelector))themeAce(e.target);
  },{capture:true,signal});
  document.querySelectorAll(aceSelector).forEach(themeAce);
  function closeEditor(focus=true) {
    if (!expanded) return;
    const previous=expanded;
    previous.classList.remove('code-expanded');
    const button=previous.querySelector('.expand-code');
    if(button){button.textContent='全屏';button.setAttribute('aria-pressed','false');}
    expanded=null;
    layoutAce(previous);
    if(focus && returnFocus?.isConnected) returnFocus.focus({preventScroll:true});
  }
  function expand(container,button) {
    if(expanded===container){closeEditor();return;}
    closeEditor(false);
    expanded=container;returnFocus=button;
    container.classList.add('code-expanded');
    button.textContent='收起';button.setAttribute('aria-pressed','true');
    requestAnimationFrame(()=>layoutAce(container));
  }
  function editableFocus() {
    let active=document.activeElement;
    if(active?.tagName==='IFRAME'){
      try{active=active.contentDocument.activeElement;}catch(_){return false;}
    }
    return isInput(active);
  }
  function measure() {
    const width=viewport?.width || innerWidth;
    if(Math.abs(width-lastWidth)>80){
      baseline=innerHeight;
      lastWidth=width;
      if(narrow()){
        // Streamlit may expand the desktop sidebar when a phone rotates.
        requestAnimationFrame(() => {
          document.querySelector('[data-testid="stSidebar"][data-collapsed="false"] [data-testid="stSidebarCollapseButton"] button')?.click();
        });
      }
    }
    const height=viewport?.height || innerHeight;
    const offset=viewport?.offsetTop || 0;
    const active=editableFocus();
    if(!active) baseline=Math.max(height,innerHeight);
    const keyboard=narrow() && active && (viewport?.scale || 1) <= 1.05 && Math.max(innerHeight,baseline)-height>110;
    root.classList.toggle('keyboard-open',keyboard);
    root.style.setProperty('--visual-height',height+'px');
    root.style.setProperty('--visual-offset',offset+'px');
    root.style.setProperty('--keyboard-inset',(keyboard?Math.max(0,innerHeight-height-offset):0)+'px');
    if(!narrow())closeEditor(false);
    if(expanded && !expanded.isConnected){expanded=null;returnFocus=null;}
    if(expanded)layoutAce(expanded);
  }
  function insert(container,text) {
    const {ace,area}=editor(container);
    const paired=['()', '[]', '{}', "''", '""'].includes(text);
    if(ace){
      const selected=ace.getSelectedText();
      ace.focus();
      ace.insert(paired ? text[0]+selected+text[1] : text);
      if(paired && !selected)ace.navigateLeft(1);
      return;
    }
    if(!area || area.disabled || area.readOnly)return;
    const saved={start:area.selectionStart,end:area.selectionEnd};
    const value=area.value;
    const selected=value.slice(saved.start,saved.end);
    if(paired)text=text[0]+selected+text[1];
    const next=value.slice(0,saved.start)+text+value.slice(saved.end);
    if(area.maxLength>=0 && next.length>area.maxLength)return;
    const setter=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set;
    setter.call(area,next);
    area.dispatchEvent(new Event('input',{bubbles:true}));
    area.focus({preventScroll:true});
    const cursor=saved.start+text.length-(paired && !selected?1:0);
    area.setSelectionRange(cursor,cursor);
  }
  document.addEventListener('pointerdown',e=>{
    if(e.target.closest('.code-tools button'))e.preventDefault();
  },{signal});
  document.addEventListener('click',e=>{
    const toggle=e.target.closest('.mentor-rail-toggle');
    if(toggle){
      const rail=toggle.closest('.st-key-mentor-rail');
      toggle.setAttribute('aria-expanded',String(toggle.getAttribute('aria-expanded')!=='true'));
      rail.scrollTop=0;
      return;
    }
    const key=e.target.closest('.code-tools button');
    if(key){
      const container=toolContainer(key);
      if(!container)return;
      if(key.classList.contains('expand-code'))expand(container,key);
      else insert(container,key.textContent==='缩进'?'    ':key.textContent);
      return;
    }
    if(e.target.closest('.sheet-counter'))document.querySelector('.st-key-answer-panel')?.scrollIntoView({block:'start'});
  },{signal});
  document.addEventListener('keydown',e=>{if(e.key==='Escape')closeEditor();},{signal});
  document.addEventListener('focusin',()=>{measure();setTimeout(measure,350);},{signal});
  document.addEventListener('focusout',()=>setTimeout(measure,120),{signal});
  window.addEventListener('resize',measure,{signal});
  viewport?.addEventListener('resize',measure,{signal});
  viewport?.addEventListener('scroll',measure,{signal});
  window[id]={dispose(){events.abort();}};
  measure();
})();
