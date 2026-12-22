import { MAPS_META, ensureCoreLoaded } from './data';
import { ensureMapBoundsLoaded, getMapBoundsSync } from './extras-data';
import type { GuideWindow } from './guide/engine-context';
import { pickPrimaryAtlasMapKey } from './live-location';

type AtlasPosition = Parameters<typeof pickPrimaryAtlasMapKey>[1];

/** Open the interior or atlas map containing a live position, or the region map when it is unknown. */
export function openMapAt(zoneId: number | null | undefined, pos: AtlasPosition): void {
  const win = window as GuideWindow;
  const openRegionMap = () => win.openWorldMapModal?.();
  if (zoneId === null || zoneId === undefined) {
    openRegionMap();
    return;
  }
  const open = () => {
    const mapKey = pickPrimaryAtlasMapKey(zoneId, pos, getMapBoundsSync(), MAPS_META);
    const meta = mapKey ? MAPS_META[mapKey] : undefined;
    if (meta?.int && win.openInteriorMap) {
      win.openInteriorMap(Number(mapKey));
    } else if (meta && win.openAtlasZoomByZid) {
      win.openAtlasZoomByZid(Number(mapKey), '');
    } else {
      openRegionMap();
    }
  };
  if (getMapBoundsSync() && Object.keys(MAPS_META).length) {
    open();
    return;
  }
  void Promise.all([ensureCoreLoaded(), ensureMapBoundsLoaded()]).then(open).catch(openRegionMap);
}
