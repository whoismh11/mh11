/*
	By MH11 - terminal-style preloader.
	Shows immediately (inline div in index.html), then fades out once
	the Vue app has mounted and fonts are ready — with a hard timeout
	so it can never trap the page. Pure vanilla JS, no libraries.
*/

(function () {
	'use strict';

	var preloader = document.getElementById('preloader');
	if (!preloader) return;

	var hidden = false;

	function hide() {
		if (hidden) return;
		hidden = true;
		window.__preloaderHidden = true;
		preloader.classList.add('preload-done');
		try {
			window.dispatchEvent(new CustomEvent('preloader:hide'));
		} catch (e) {
			// Ignore if CustomEvent is unavailable
		}
		// Remove from the DOM after the fade so it never intercepts clicks.
		window.setTimeout(function () {
			if (preloader.parentNode) preloader.parentNode.removeChild(preloader);
		}, 450);
	}

	function whenReady() {
		// Wait for the Vue app to mount (h1 populated with real text,
		// not the raw {{name}} template) or the fallback error message,
		// and let fonts settle.
		var waited = 0;
		var timer = window.setInterval(function () {
			waited += 50;
			var mounted = document.querySelector('header h1');
			var mountedOk = mounted && mounted.textContent.trim() &&
				mounted.textContent.indexOf('{{') === -1;
			var failed = Boolean(document.querySelector('#app .noscript-msg'));
			if (mountedOk || failed || waited > 2500) {
				window.clearInterval(timer);
				if (document.fonts && document.fonts.ready) {
					document.fonts.ready.then(function () { hide(); }).catch(hide);
				} else {
					hide();
				}
			}
		}, 50);
	}

	if (document.readyState === 'complete') {
		whenReady();
	} else {
		window.addEventListener('load', whenReady, { once: true });
	}

	// Hard fallback: never keep the preloader longer than 3.5s.
	// Also removes it instantly if the page is hidden/unloaded.
	window.setTimeout(hide, 3500);
	document.addEventListener('visibilitychange', function () {
		if (document.visibilityState === 'hidden') hide();
	});
	window.addEventListener('pagehide', hide);
})();
