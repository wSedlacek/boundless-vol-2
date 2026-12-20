export type CssKeyframes = Readonly<Record<string, Readonly<Record<string, string>>>>;
export type CssRule = readonly [selector: string, body: string | CssKeyframes | ReadonlyArray<CssRule>];
export type CssRuleList = ReadonlyArray<CssRule>;
