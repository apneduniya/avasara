/**
 * Opens a URL in a new tab. If popup is blocked, navigates in current tab instead.
 * Uses anchor element + click for reliable cross-browser behavior (avoids Brave dual-navigation bug
 * where both new tab and current tab would navigate).
 *
 * @param url - The URL to open. Can be a string or a Promise that resolves to a string.
 */
export function openNewTab(url: string | (() => Promise<string>)): void {
  const openWithAnchor = (targetUrl: string) => {
    const a = document.createElement("a");
    a.href = targetUrl;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  if (typeof url === "string") {
    openWithAnchor(url);
  } else {
    url()
      .then(openWithAnchor)
      .catch(() => {});
  }
}
