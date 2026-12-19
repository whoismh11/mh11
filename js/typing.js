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
	if (!fullText) return;

	if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
		el.textContent = fullText;
		el.classList.add('typed-done');
		return;
	}

	// Keep the full text in place until typing actually starts, and
	// never leave a partial line if the tab is hidden or Vue re-renders.
	var i = 0;
	var timer = setInterval(function () {
		i += 2;
		if (document.visibilityState === 'hidden') {
			el.textContent = fullText;
			clearInterval(timer);
			el.classList.add('typed-done');
			return;
		}
		el.textContent = fullText.slice(0, i);
		if (i >= fullText.length) {
			clearInterval(timer);
			el.classList.add('typed-done');
		}
	}, 18);
	el._typingTimer = timer;
})();
