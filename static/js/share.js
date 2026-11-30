// Opens the share links of social/_share_buttons.html in a popup. Without JS they open in a new tab.
(() => {
  "use strict";

  const POPUP_WIDTH = 600;
  const POPUP_HEIGHT = 640;

  document.addEventListener("click", (event) => {
    const link = event.target instanceof Element ? event.target.closest("[data-share-popup]") : null;
    if (!link) return;

    const left = window.screenX + Math.max(0, (window.outerWidth - POPUP_WIDTH) / 2);
    const top = window.screenY + Math.max(0, (window.outerHeight - POPUP_HEIGHT) / 2);
    const features = `width=${POPUP_WIDTH},height=${POPUP_HEIGHT},left=${left},top=${top},resizable=yes,scrollbars=yes`;
    const popup = window.open(link.href, "share-dialog", features);
    if (popup) {
      popup.opener = null; // same protection as rel="noopener"
      event.preventDefault();
    }
    // Popup blocked: the link's default target="_blank" navigation happens.
  });
})();
