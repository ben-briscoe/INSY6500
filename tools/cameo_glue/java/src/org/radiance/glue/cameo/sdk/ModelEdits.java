package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.nomagic.magicdraw.core.Project;

/** Common readiness check using supported persistence and editing APIs. */
final class ModelEdits {
    private ModelEdits() { }

    static Editing requireIdle(Project project) {
        if (project == null || project.getPrimaryProject() == null
                || project.getPrimaryProject().isClosed() || project.getPrimaryProject().isReadOnly()) {
            throw new IllegalArgumentException("Open an editable primary project before applying library updates");
        }
        Editing editing = Editing.getInstance(project);
        if (editing.isBusy() || editing.getCommandForAppending() != null) {
            throw new IllegalStateException("Finish the current Cameo edit before applying library updates");
        }
        return editing;
    }
}
