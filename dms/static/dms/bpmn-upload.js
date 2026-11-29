'use strict';
if(window.parent!==window)window.parent.postMessage({type:'ims-document-uploaded',...JSON.parse(document.getElementById('process-upload-result').textContent)},location.origin);
