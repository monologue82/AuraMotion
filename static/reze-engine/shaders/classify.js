// Material preset types for NPR pipeline dispatch.
// Mapping is explicit — the consumer provides a MaterialPresetMap that assigns
// material names to presets. Unmapped materials fall back to "default" (Principled BSDF).
export function resolvePreset(materialName, map) {
    if (!map)
        return "default";
    for (const [preset, names] of Object.entries(map)) {
        if (names && names.includes(materialName))
            return preset;
    }
    return "default";
}
