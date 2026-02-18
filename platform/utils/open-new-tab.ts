/**
 * Opens a URL in a new tab. Uses anchor (avoids Brave dual-nav).
 * Async URLs fall back to same-tab (opener can't control child on mobile).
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
    a.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
    a.remove();
  };

  if (typeof url === "string") {
    openWithAnchor(url);
  } else {
    url()
      .then((u) => {
        window.location.href = u;
      })
      .catch(() => {});
  }
}
