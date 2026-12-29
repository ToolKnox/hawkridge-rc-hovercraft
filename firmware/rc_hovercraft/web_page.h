// RC hovercraft - the phone page served at http://192.168.4.1/ (one file, no internet needed).
// Copyright (c) 2026 Hawkridge. MIT licence, see firmware/LICENSE.
//
// The page sends GET /cmd?l=&t=&s=&a=&seq= every 100 ms, also when nothing changed (heartbeat). When the board stops
// hearing it for 500 ms it stops both motors and disarms; the page then shows DISARMED and must be armed again.
#pragma once

static const char WEB_PAGE[] = R"HTML(<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>RC hovercraft</title>
<style>
body{font-family:sans-serif;margin:0;padding:12px;background:#111;color:#eee;touch-action:none;user-select:none}
h1{font-size:18px;margin:0 0 8px}
#bar{display:flex;justify-content:space-between;font-size:16px;margin-bottom:8px}
#state{font-weight:bold}
#warn{color:#fb0;min-height:20px}
#msg{color:#f66;min-height:20px}
button{font-size:20px;padding:14px;border:0;border-radius:8px;width:100%;margin:6px 0}
#arm{background:#2a2}#arm.on{background:#c22}
#lift{background:#444;color:#eee}#lift.on{background:#28c}
label{display:block;margin-top:14px}
input[type=range]{width:100%;height:44px}
</style></head><body>
<h1>RC hovercraft</h1>
<div id="bar"><span id="state">-</span><span id="pack">- V</span><span id="link">no link</span></div>
<div id="warn"></div><div id="msg"></div>
<button id="arm">ARM</button>
<button id="lift">LIFT OFF</button>
<label>Thrust <span id="tv">0</span> %<input id="thrust" type="range" min="0" max="100" value="0"></label>
<label>Steering <span id="sv">0</span> %<input id="steer" type="range" min="-100" max="100" value="0"></label>
<script>
var seq=0,armed=false,armSeq=0,lift=false,busy=false,lastOk=0;
var $=function(i){return document.getElementById(i)};
function safe(){lift=false;$('thrust').value=0;show()}
function show(){
 $('arm').textContent=armed?'DISARM':'ARM';$('arm').className=armed?'on':'';
 $('lift').textContent=lift?'LIFT ON':'LIFT OFF';$('lift').className=lift?'on':'';
 $('tv').textContent=$('thrust').value;$('sv').textContent=$('steer').value}
$('arm').onclick=function(){if(armed){armed=false;safe()}else{safe();armed=true;armSeq=seq+1}show()};
$('lift').onclick=function(){if(armed){lift=!lift;show()}};
$('thrust').oninput=function(){if(!armed)this.value=0;show()};
$('steer').oninput=show;
['change','pointerup','touchend','mouseup'].forEach(function(e){
 $('steer').addEventListener(e,function(){$('steer').value=0;show()})});
function upd(j){
 $('state').textContent=j.state+(j.reason?' ('+j.reason+')':'');
 $('pack').textContent=(j.mv/1000).toFixed(2)+' V';
 $('warn').textContent=j.warn?'Battery low: land and charge (below 7.0 V)':'';
 if(j.msg)$('msg').textContent=j.msg;
 if(armed&&j.seq>=armSeq&&j.state!='ARMED'&&j.state!='LOW_BATT'){armed=false;safe();
  if(!j.msg)$('msg').textContent='Stopped: '+(j.reason||'disarmed')}
 if(j.state=='ARMED'&&!j.msg)$('msg').textContent=''}
function send(){
 if(busy)return;busy=true;seq++;
 var q='l='+(lift?1:0)+'&t='+$('thrust').value+'&s='+$('steer').value+'&a='+(armed?1:0)+'&seq='+seq;
 var c=new AbortController(),tm=setTimeout(function(){c.abort()},400);
 fetch('/cmd?'+q,{cache:'no-store',signal:c.signal}).then(function(r){return r.json()}).then(function(j){
  lastOk=Date.now();upd(j)}).catch(function(){}).then(function(){clearTimeout(tm);busy=false;
  var ok=Date.now()-lastOk<500;$('link').textContent=ok?'link ok':'no link';
  if(!ok&&armed){armed=false;safe();$('msg').textContent='Stopped: link lost'}})}
setInterval(send,100);show();
</script></body></html>
)HTML";
