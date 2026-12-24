// Pictures of layers. The service draws them for people who may see the place; they are fetched with the session, never from
// an address that others could open, and kept in the memory of this page only.
import { useCallback, useEffect, useState } from 'react';
import { esgDownloadBlob } from '../../../../lib/esgApi';
import { errorText } from '../ui';

const kept = new Map();
function load(path, who) {
  const key = `${who} ${path}`;
  const picture = kept.get(key) || esgDownloadBlob(path).then(({ blob }) => createImageBitmap(blob));
  kept.delete(key);
  kept.set(key, picture); // newest last
  if (kept.size > 16) kept.delete(kept.keys().next().value);
  picture.catch(() => kept.delete(key));
  return picture;
}
export const forgetPictures = () => kept.clear();

export function usePicture(path, who) {
  const [state, setState] = useState({});
  useEffect(() => {
    if (!path) return undefined;
    let live = true;
    load(path, who).then((bitmap) => live && setState({ path, bitmap }), (e) => live && setState({ path, error: errorText(e) }));
    return () => { live = false; };
  }, [path, who]);
  const current = state.path === path;
  // The picture before stays until the next one is here, so a change of layer does not flash.
  return { bitmap: path ? state.bitmap : null, error: current ? state.error : null, loading: Boolean(path) && !current, shown: current ? path : null };
}

/** A canvas that shows a part of a picture: from `from` to `to` of its width. Returns the canvas, its number of paintings and what it shows. */
export function usePainted(picture, from = 0, to = 1) {
  const [canvas] = useState(() => (typeof document === 'undefined' ? null : document.createElement('canvas')));
  const [stamp, setStamp] = useState(0);
  const paint = useCallback((target) => {
    const { bitmap } = picture;
    if (target.width !== bitmap.width || target.height !== bitmap.height) Object.assign(target, { width: bitmap.width, height: bitmap.height });
    const context = target.getContext('2d');
    context.clearRect(0, 0, target.width, target.height);
    const [a, b] = [Math.round(from * bitmap.width), Math.round(to * bitmap.width)];
    if (b > a) context.drawImage(bitmap, a, 0, b - a, bitmap.height, a, 0, b - a, bitmap.height);
    if (from > 0 && b > a) { // the divider
      context.fillStyle = 'white';
      context.fillRect(a, 0, Math.max(1, Math.round(bitmap.width / 250)), bitmap.height);
    }
  }, [picture.bitmap, from, to]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!picture.bitmap) return;
    paint(canvas);
    setStamp((n) => n + 1);
  }, [paint, picture.bitmap, canvas]);
  return picture.bitmap && stamp ? { canvas, stamp } : null;
}
