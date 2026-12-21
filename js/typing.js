/*
	By MH11 - terminal typing effect for the hero job description.
	Pure vanilla JS (no libraries): types the text character by
	character with a blinking cursor, and respects
	prefers-reduced-motion by showing the full text instantly.
	If anything goes wrong, the full text is simply left in place.
*/

(function () {
	'use strict';

	var el = document.querySelector('.typed-line');
	if (!el) return;

	var fullText = (el.getAttribute('data-text') || el.textContent || '').trim();
	if (!fullText || fullText.indexOf('{{') !== -1) return;

	if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
		el.textContent = fullText;
		el.classList.add('typed-done');
		return;
	}

	var started = false;
	var fallbackTimer = null;

	function startTyping() {
		if (started) return;
		started = true;
		if (fallbackTimer !== null) {
			window.clearTimeout(fallbackTimer);
			fallbackTimer = null;
		}

		// Preserve rendered block height while typing to prevent hero layout shift.
		var fullHeight = el.offsetHeight;
		if (fullHeight > 0) {
			el.style.minHeight = fullHeight + 'px';
		}

		var i = 0;
		var timer = null;

		function finish() {
			if (timer !== null) {
				clearInterval(timer);
				timer = null;
			}
			el.textContent = fullText;
			el.style.minHeight = '';
			el.classList.add('typed-done');
			document.removeEventListener('visibilitychange', onVisibilityChange);
		}

		function onVisibilityChange() {
			if (document.visibilityState === 'hidden') {
				finish();
			}
		}

		if (document.visibilityState === 'hidden') {
			finish();
			return;
		}

		document.addEventListener('visibilitychange', onVisibilityChange);
		el.textContent = '';

		timer = setInterval(function () {
			i += 2;
			if (i >= fullText.length) {
				finish();
				return;
			}
			el.textContent = fullText.slice(0, i);
		}, 18);
		el._typingTimer = timer;
	}

	var preloader = document.getElementById('preloader');
	if (!preloader || preloader.classList.contains('preload-done') || window.__preloaderHidden) {
		startTyping();
	} else {
		window.addEventListener('preloader:hide', startTyping, { once: true });
		// Fallback in case preload.js failed to load and CSS failsafe hid the overlay.
		fallbackTimer = window.setTimeout(startTyping, 5000);
	}
})();
