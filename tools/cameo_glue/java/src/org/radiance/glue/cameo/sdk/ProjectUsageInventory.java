package org.radiance.glue.cameo.sdk;

import com.nomagic.ci.persistence.IAttachedProject;
import com.nomagic.ci.persistence.IProject;
import com.nomagic.ci.persistence.IPrimaryProject;
import com.nomagic.ci.persistence.versioning.IVersionDescriptor;
import com.nomagic.magicdraw.core.Project;
import com.nomagic.magicdraw.core.ProjectUtilities;
import com.nomagic.magicdraw.core.project.ProjectDescriptor;
import com.nomagic.magicdraw.core.project.ProjectDescriptorsFactory;

import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Supplier;

/** Read-only public-API inventory of the native project's attached libraries.
 * No repository update, textual parsing, or private service lookup is performed.
 */
public final class ProjectUsageInventory {
    private static final int MAX_ATTACHMENTS = 4096;

    private ProjectUsageInventory() { }

    public static Map<String, Object> capture(Project project) {
        if (project == null) { throw new IllegalArgumentException("No open project"); }
        IPrimaryProject primary = project.getPrimaryProject();
        if (primary == null) { throw new IllegalArgumentException("No primary project is available"); }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-project-usage-inventory-v1");
        result.put("scope", "public-api-read-only-primary-and-transitive-attachments");
        result.put("primary", describe(primary));
        result.put("project_descriptor", descriptor(ProjectDescriptorsFactory.getDescriptorForProject(project)));

        Set<String> directIds = new LinkedHashSet<>();
        for (IAttachedProject attached : ProjectUtilities.getAttachedProjects(primary)) {
            directIds.add(attached.getProjectID());
        }
        Collection<IAttachedProject> attachedProjects = ProjectUtilities.getAllAttachedProjects(project);
        if (attachedProjects.size() > MAX_ATTACHMENTS) {
            throw new IllegalArgumentException("Project usage inventory exceeds supported attachment limit");
        }
        List<Map<String, Object>> attachments = new ArrayList<>();
        for (IAttachedProject attached : attachedProjects) {
            Map<String, Object> row = describe(attached);
            row.put("direct", directIds.contains(attached.getProjectID()));
            attachments.add(row);
        }
        result.put("attached_projects", attachments);
        result.put("attached_project_count", attachments.size());
        return result;
    }

    private static Map<String, Object> describe(IProject project) {
        Map<String, Object> result = new LinkedHashMap<>();
        read(result, "project_id", project::getProjectID);
        read(result, "name", project::getName);
        read(result, "location_uri", () -> string(project.getLocationURI()));
        read(result, "version", () -> {
            IVersionDescriptor version = ProjectUtilities.getVersion(project);
            return version == null ? "" : string(version.getName());
        });
        read(result, "save_id", () -> string(ProjectUtilities.getSaveID(project)));
        read(result, "resource_id", () -> string(ProjectUtilities.getResourceID(project)));
        read(result, "standard_system_profile", () -> ProjectUtilities.isStandardSystemProfile(project));
        read(result, "remote", () -> ProjectUtilities.isRemote(project));
        read(result, "esi", () -> ProjectUtilities.isFromEsiServer(project));
        read(result, "read_only", project::isReadOnly);
        return result;
    }

    private static Map<String, Object> descriptor(ProjectDescriptor descriptor) {
        if (descriptor == null) { return Map.of("available", false); }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("available", true);
        read(result, "uri", () -> string(descriptor.getURI()));
        read(result, "representation", descriptor::getRepresentationString);
        read(result, "remote", descriptor::isRemote);
        return result;
    }

    private static String string(Object value) { return value == null ? "" : value.toString(); }

    @SuppressWarnings("unchecked")
    private static void read(Map<String, Object> result, String field, Supplier<?> getter) {
        try {
            Object value = getter.get();
            result.put(field, value == null ? "" : value);
        } catch (RuntimeException failure) {
            result.put(field, "");
            Map<String, String> errors = (Map<String, String>) result.computeIfAbsent(
                    "read_errors", ignored -> new LinkedHashMap<String, String>());
            errors.put(field, failure.getClass().getSimpleName() + ": " + string(failure.getMessage()));
        }
    }
}
