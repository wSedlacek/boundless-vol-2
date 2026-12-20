export type GuideSpritesIndex = Record<string, Array<Array<string>>>;

declare const __GUIDE_SPRITES__: GuideSpritesIndex;

// Build-time sprite dependencies for each virtual card, loaded only by the guide.
export default __GUIDE_SPRITES__;
