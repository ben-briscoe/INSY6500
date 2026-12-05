package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

/** Detects saved, unsaved, project-usage and diagram changes during a read-only snapshot. */
public final class ConfigurationCaptureState {
    private final Object project, undo, redo;
    private final boolean dirty;
    private final String dirtyType;
    private final Map<String, Object> projectUsage;
    private final Set<String> diagramIds;

    public ConfigurationCaptureState(Object project, Object undo, Object redo, boolean dirty, String dirtyType,
            Map<String, Object> projectUsage, Set<String> diagramIds) {
        this.project = project; this.undo = undo; this.redo = redo;
        this.dirty = dirty; this.dirtyType = dirtyType;
        this.projectUsage = normalizedUsage(projectUsage);
        this.diagramIds = Set.copyOf(diagramIds);
    }

    public void requireUnchanged(ConfigurationCaptureState actual) {
        if (project != actual.project || undo != actual.undo || redo != actual.redo || dirty != actual.dirty
                || !java.util.Objects.equals(dirtyType, actual.dirtyType) || !projectUsage.equals(actual.projectUsage)
                || !diagramIds.equals(actual.diagramIds)) {
            throw new IllegalStateException("The Cameo project changed during configuration capture. "
                    + "The captured result was not accepted; finish the edit or library update and retry.");
        }
    }

    private static Map<String, Object> normalizedUsage(Map<String, Object> usage) {
        Map<String, Object> result = new LinkedHashMap<>(usage);
        if (usage.get("attached_projects") instanceof java.util.List<?> rows) {
            ArrayList<Object> sorted = new ArrayList<>(rows);
            sorted.sort(Comparator.comparing(row -> String.valueOf(Json.object(row).get("project_id"))));
            result.put("attached_projects", java.util.List.copyOf(sorted));
        }
        return Map.copyOf(result);
    }
}
