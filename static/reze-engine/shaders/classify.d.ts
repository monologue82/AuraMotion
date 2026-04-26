export type MaterialPreset = "default" | "face" | "hair" | "body" | "eye" | "stockings" | "metal" | "cloth_smooth" | "cloth_rough";
export type MaterialPresetMap = Partial<Record<MaterialPreset, string[]>>;
export declare function resolvePreset(materialName: string, map: MaterialPresetMap | undefined): MaterialPreset;
//# sourceMappingURL=classify.d.ts.map