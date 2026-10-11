// Longest edge the backend receives. The vision models gain nothing from more
// pixels than this, and an un-resized phone photo base64-encodes to several MB.
export const MAX_IMAGE_EDGE = 1024;

/**
 * Downscale a data URL so its longest edge is at most MAX_IMAGE_EDGE.
 * Images already within the limit are returned unchanged.
 *
 * @param {string} dataUrl
 * @returns {Promise<string>} a JPEG/PNG data URL
 */
export function downscaleDataUrl(dataUrl, maxEdge = MAX_IMAGE_EDGE) {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => {
      const longest = Math.max(img.width, img.height);
      if (longest <= maxEdge) {
        resolve(dataUrl);
        return;
      }
      const scale = maxEdge / longest;
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(img.width * scale);
      canvas.height = Math.round(img.height * scale);
      const ctx = canvas.getContext('2d');
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      resolve(canvas.toDataURL('image/jpeg', 0.92));
    };
    // On decode failure keep the original: the backend validates it anyway.
    img.onerror = () => resolve(dataUrl);
    img.src = dataUrl;
  });
}
