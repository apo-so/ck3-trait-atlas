(async function unpackAtlas(){
 'use strict';
 const loading=document.getElementById("opening");
 function bin(s){
  if(Uint8Array.fromBase64)return Uint8Array.fromBase64(s);
  const a=atob(s),v=new Uint8Array(a.length);
  for(let i=0;i<a.length;i++)v[i]=a.charCodeAt(i);
  return v
 }
 try{
  if(typeof DecompressionStream!=="function")throw Error('此浏览器不支持本地解压，请用新版 Edge 或 Chrome 打开。');
  const dataNode=document.getElementById('reader-data');
  const packet=new Blob([bin(dataNode.textContent)]).stream().pipeThrough(new DecompressionStream('gzip'));
  const {data,images,extra,tips}=await new Response(packet).json();
  const raw=JSON.parse(document.getElementById('reader-art').textContent);
  dataNode.remove();document.getElementById('reader-art').remove();
  const urls=[],icons=Object.create(null);
  function url(i){
   if(urls[i])return urls[i];
   return urls[i]='data:image/webp;base64,'+raw[i]
  }
  for(const [k,i]of Object.entries(images)){
   Object.defineProperty(icons,k,{enumerable:true,get:()=>url(i)})
  }
  function originalPanel(){return extra.replace(/@art-(\d+)@/g,(_,i)=>'data:image/webp;base64,'+raw[+i])}
  startAtlas(data,icons,originalPanel,tips);
  document.documentElement.dataset.opened="yes";
  performance.mark('atlas-readable');loading.remove()
 }catch(e){
  loading.hidden=false;loading.style.animation='none';
  loading.textContent='图鉴打开失败。'+(e.message||'请重新获取完整的 HTML 文件。');
  console.error(e)
 }
})();
