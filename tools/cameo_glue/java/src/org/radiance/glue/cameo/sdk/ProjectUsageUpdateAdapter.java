package org.radiance.glue.cameo.sdk;

import com.nomagic.ci.persistence.IAttachedProject;
import com.nomagic.ci.persistence.IPrimaryProject;
import com.nomagic.ci.persistence.versioning.IVersionDescriptor;
import com.nomagic.magicdraw.core.Project;
import com.nomagic.magicdraw.core.ProjectUtilities;
import com.nomagic.magicdraw.core.project.ProjectDescriptor;
import com.nomagic.magicdraw.core.project.ProjectDescriptorsFactory;
import com.nomagic.magicdraw.esi.EsiUtils;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.radiance.glue.cameo.ProjectUsageUpdatePlan;

/** Requests one public ESI module update; never updates all usages or invents an undo command. */
public final class ProjectUsageUpdateAdapter {
    public Map<String, Object> preview(Project project, ProjectUsageUpdatePlan plan) {
        requireIdle(project);
        Prepared current = prepare(project, plan);
        return report(current, plan);
    }

    public Map<String, Object> apply(Project project, ProjectUsageUpdatePlan plan) {
        requireIdle(project);
        Prepared current = prepare(project, plan); // Recheck after the review dialog.
        Map<String, Object> result = report(current, plan);
        if (!current.changed()) { return result; }
        result.put("phase", "requested");
        result.put("verification_required", true);
        result.put("save_required", true);
        result.put("request_attempted", true);
        try {
            EsiUtils.updateModule(project, current.attachment(), current.descriptor(), plan.desiredVersion());
            result.put("request_returned", true);
        } catch (Exception error) {
            // An exception does not establish rollback or prove that no asynchronous
            // work began. Require a fresh audit before another request is considered.
            if (error instanceof InterruptedException) { Thread.currentThread().interrupt(); }
            result.put("valid", false);
            result.put("phase", "request-error");
            result.put("request_returned", false);
            result.put("request_error", error.getClass().getSimpleName() + ": " + error.getMessage());
        }
        try { result.put("observed_after_request", describe(project, find(project, plan)).report()); }
        catch (RuntimeException error) {
            result.put("post_request_read_error", error.getClass().getSimpleName() + ": " + error.getMessage());
        }
        // A returned API call or observed version is not a semantic identity audit.
        // The caller permits one pending request and clears it only after a fresh
        // public snapshot checks the actual attachment and the affected definitions.
        return result;
    }

    private static Prepared prepare(Project project, ProjectUsageUpdatePlan plan) {
        IAttachedProject attachment = find(project, plan);
        ProjectUsageUpdatePlan.State state = describe(project, attachment);
        boolean changed = plan.inspect(state);
        ProjectDescriptor descriptor = ProjectDescriptorsFactory.createProjectDescriptor(
                ProjectUtilities.getURI(attachment.getLocationURI()));
        return new Prepared(attachment, descriptor, state, changed);
    }

    private static IAttachedProject find(Project project, ProjectUsageUpdatePlan plan) {
        IPrimaryProject primary = project.getPrimaryProject();
        if (primary == null || !plan.projectId().equals(primary.getProjectID())) {
            throw new IllegalArgumentException("Open the primary project identified by this update plan");
        }
        List<IAttachedProject> matches = ProjectUtilities.getAttachedProjects(primary).stream()
                .filter(value -> plan.attachmentProjectId().equals(value.getProjectID())).toList();
        if (matches.size() != 1) {
            throw new IllegalArgumentException("Expected exactly one matching direct attachment; found " + matches.size());
        }
        return matches.get(0);
    }

    private static ProjectUsageUpdatePlan.State describe(Project project, IAttachedProject attachment) {
        IVersionDescriptor version = ProjectUtilities.getVersion(attachment);
        return new ProjectUsageUpdatePlan.State(project.getPrimaryProject().getProjectID(),
                attachment.getProjectID(), attachment.getLocationURI().toString(),
                version == null ? "" : version.getName(), ProjectUtilities.getSaveID(attachment),
                true, ProjectUtilities.isFromEsiServer(attachment),
                ProjectUtilities.isStandardSystemProfile(attachment));
    }

    private static void requireIdle(Project project) {
        ModelEdits.requireIdle(project);
    }

    private static Map<String, Object> report(Prepared prepared, ProjectUsageUpdatePlan plan) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-project-usage-update-report-v1");
        result.put("valid", true);
        result.put("description", plan.description());
        result.put("phase", "preview");
        result.put("undoable", false);
        result.put("applied", false);
        result.put("verification_required", false);
        result.put("save_required", false);
        result.put("semantic_identity_verified", false);
        result.put("current_attachment", prepared.state().report());
        result.put("desired_version", plan.desiredVersion());
        result.put("changes", plan.changes(prepared.attachment().getName()));
        return result;
    }

    private record Prepared(IAttachedProject attachment, ProjectDescriptor descriptor,
                            ProjectUsageUpdatePlan.State state, boolean changed) { }
}
