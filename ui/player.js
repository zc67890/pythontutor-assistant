export default function({parentElement: root, data}) {
  const find = id => root.querySelector("#" + id);
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const {frames, source} = data;
  const code = find("code"), watch = find("watch"), stage = find("bars");
  const own = !!frames[0].variables;
  const seek = find("seek"), play = find("play"), speed = find("speed");
  let pos = 0, timer = null, copyTimer = null;
  find("title").textContent = data.title;
  find("complexity").textContent = data.note;
  find("done").textContent = data.legend;
  find("done").hidden = own;
  const question=find("prediction");
  question.hidden=!data.prediction;
  if (data.prediction) {
    question.querySelector("p").textContent=data.prediction[0];
    question.querySelector("details div").textContent=data.prediction[1];
    question.querySelector("details").open=false;
  }
  const names = [...new Set(frames.flatMap(f=>Object.keys(f.variables || {})))];
  const lists = names.filter(k=>frames.some(f=>Array.isArray(f.variables[k])));
  watch.replaceChildren();
  if (own) {
    for (const k of lists) watch.add(new Option(k,k));
    if (names.some(k=>frames.some(f=>typeof f.variables[k]==="number"))) watch.add(new Option("数字变量",""));
    watch.hidden = !watch.options.length;
    pos = Math.max(0,frames.findIndex(f=>watch.value ? f.variables[watch.value]?.length : Object.keys(f.variables).length));
  }
  const view = f => {
    if (!own) return {values:f.values};
    if (watch.value) {
      const list = f.variables[watch.value];
      return {values:Array.isArray(list) ? list : []};
    }
    const labels = Object.keys(f.variables).filter(k=>typeof f.variables[k]==="number");
    return {values:labels.map(k=>f.variables[k]),labels};
  };
  const rawLines = source.split(/\r\n?|\n/);
  const lines = rawLines.map((line,index)=>{
    const item=el("div",""), n=el("i","",index+1);
    item.append(n);
    line.split(/\b(for|in|if|else|while|def|return|print|range|len|break|continue|import|from|and|or|not|class|try|except)\b/g)
        .forEach((part,i)=>item.append(i%2 ? el("em","",part) : document.createTextNode(part)));
    return item;
  });
  code.replaceChildren(...lines);
  const stop = () => { clearInterval(timer); timer=null; };
  const controls = () => {
    const last=pos===frames.length-1;
    find("reset").disabled = find("prev").disabled = pos===0;
    find("last").disabled = find("next").disabled = last;
    play.disabled=frames.length===1;
    play.querySelector("b").textContent=timer ? "暂停" : last ? "重播" : "播放";
    find("symbol").setAttribute("d",timer ? "M6 5h3v14H6zM15 5h3v14h-3z" : "M6 4L19 12L6 20Z");
    find("step").textContent=(pos+1)+" / "+frames.length;
    seek.value=pos;
  };
  let low, high, minWidth;
  const configure = () => {
    const all=frames.flatMap(f=>view(f).values);
    low=Math.min(0,...all);
    high=Math.max(0,...all);
    if (low===high) high=1;
    minWidth=Math.max(32,...all.map(x=>String(x).length*8+6));
    if (own && !watch.value) minWidth=Math.max(minWidth,...names.map(k=>k.length*14+4));
  };
  const draw = () => {
    const f=frames[pos], previous=frames[Math.max(pos-1,0)];
    const {values,labels}=view(f), before=view(previous).values;
    const scope=f.scope==="<module>" ? "主程序" : f.scope;
    const local = f.variables || {a:values,...f.local};
    const stats=own ? {"作用域":scope,"数值":values.length} : f.stats;
    find("stats").replaceChildren(...Object.entries(stats).map(([k,v])=>{
      const node=el("span","",k);
      node.append(el("b","",v));
      return node;
    }));
    find("locals").replaceChildren(...Object.entries(local).map(([k,v])=>{
      return el("span","",k+" = "+(Array.isArray(v) ? "["+v.join(", ")+"]" : v));
    }));
    if (!Object.keys(local).length) find("locals").textContent="暂无数值";
    const base=12+high/(high-low)*65;
    stage.style.minWidth=values.length ? (values.length*(minWidth+3)+6)+"px" : "0";
    if (!values.length) {
      stage.replaceChildren(el("div","empty",watch.value ? "这一步没有可显示的列表元素" : "这一步还没有数值"));
    } else {
      if (stage.children.length!==values.length+1 || !stage.querySelector(".base")) {
        stage.replaceChildren(el("div","base"));
        values.forEach(()=>{
          const col=el("div","col");
          col.append(el("div","bar"),el("div","number"),el("div","index"));
          stage.append(col);
        });
      }
      stage.firstChild.style.top=base+"%";
      let focus;
      values.forEach((v,i)=>{
        const col=stage.children[i+1];
        const changed=own ? pos>0 && (labels ? previous.variables[labels[i]] : before[i])!==v : f.changed.includes(i);
        const active=own ? false : f.active.includes(i);
        const done=!own && f.done.includes(i);
        const state=changed ? "changed" : active ? "active" : done ? "complete" : "";
        col.className="col "+state;
        const h=Math.abs(v)/(high-low)*65;
        const top=v>=0 ? base-h : base;
        col.children[0].style.cssText="top:"+top+"%;height:max(3px,"+h+"%)";
        col.children[1].textContent=v;
        col.children[1].style.top=v>=0 ? "calc("+top+"% - 20px)" : "calc("+(top+h)+"% + 2px)";
        col.children[2].textContent=labels ? labels[i] : i;
        const desc=(labels ? labels[i] : "下标 "+i)+" 的值为 "+v+(changed ? "，已变化" : active ? "，当前" : done ? "，"+data.legend : "");
        col.title=desc;
        col.setAttribute("aria-label",desc);
        if (!focus && (active||changed)) focus=col;
      });
      if(focus){
        const scroll=find("scroll"), box=scroll.getBoundingClientRect(), current=focus.getBoundingClientRect();
        if(current.left<box.left || current.right>box.right) scroll.scrollLeft+=current.left-box.left-box.width/2+current.width/2;
      }
    }
    const line=lines[f.line-1];
    code.querySelector(".now")?.classList.remove("now");
    if(line) {
      line.classList.add("now");
      const panel=code.getBoundingClientRect(), box=line.getBoundingClientRect();
      if(box.top<panel.top || box.bottom>panel.bottom) code.scrollTop+=box.top-panel.top-panel.height/2;
    }
    find("line").textContent="第 "+f.line+" 行";
    find("inline").textContent="L"+f.line+"  "+rawLines[f.line-1].trim();
    find("explain").textContent=f.text;
    controls();
  };
  function move(to) {
    stop();
    pos=Math.max(0,Math.min(frames.length-1,to));
    draw();
  }
  function start() {
    if (pos===frames.length-1) pos=0;
    timer=setInterval(()=>{
      if (++pos>=frames.length-1) stop();
      draw();
    },1100/Number(speed.value));
    draw();
  }
  seek.max=frames.length-1;
  seek.oninput=()=>move(Number(seek.value));
  find("prev").onclick=()=>move(pos-1);
  find("next").onclick=()=>move(pos+1);
  find("reset").onclick=()=>move(0);
  find("last").onclick=()=>move(frames.length-1);
  speed.onchange=()=>{if(timer){stop();start();}};
  watch.onchange=()=>{configure();move(pos);};
  play.onclick=()=>{if(timer){stop();controls();}else start();};
  find("copy").onclick=async()=>{
    try {
      await navigator.clipboard.writeText(source);
      find("copy").textContent="已复制";
    } catch {
      find("copy").textContent="请选择代码";
    }
    clearTimeout(copyTimer);
    copyTimer=setTimeout(()=>{find("copy").textContent="复制代码";},1800);
  };
  configure();
  draw();
  return ()=>{stop();clearTimeout(copyTimer);};
}