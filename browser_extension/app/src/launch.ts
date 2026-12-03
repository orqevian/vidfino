document.documentElement.lang = chrome.i18n.getUILanguage();
for (const element of document.querySelectorAll<HTMLElement>("[data-i18n]")) {
  const text = chrome.i18n.getMessage(element.dataset.i18n!);
  if (text) element.textContent = text;
}
document.title = chrome.i18n.getMessage("launchPageAction") || "Open VidFino";
