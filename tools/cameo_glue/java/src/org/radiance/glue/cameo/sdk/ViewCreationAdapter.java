package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.diagram.factory.PresentationElementCreatorFactories;
import com.dassault_systemes.modeler.foundation.editing.CompositeCommand;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.kerml.Dependency;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.dassault_systemes.modeler.kerml.model.kerml.Relationship;
import com.dassault_systemes.modeler.sysml.diagram.Diagram;
import com.dassault_systemes.modeler.sysml.diagram.Diagrams;
import com.dassault_systemes.modeler.sysml.model.ElementsFactory;
import com.dassault_systemes.modeler.sysml.model.sysml.ViewDefinition;
import com.dassault_systemes.modeler.sysml.model.sysml.ViewUsage;
import com.nomagic.magicdraw.core.Project;
import com.nomagic.magicdraw.core.ProjectUtilities;
import com.nomagic.magicdraw.uml.symbols.PresentationElement;
import com.nomagic.magicdraw.uml.symbols.shapes.ShapeElement;
import java.awt.Point;
import java.awt.Rectangle;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import org.radiance.glue.cameo.Json;
import org.radiance.glue.cameo.ViewCreationPlan;

/**
 * Isolated, version-pinned presentation bridge. The vendor guide documents Diagrams;
 * public symbol-factory helpers are marked InternalApi/Deprecated in this SDK.
 * No reflection, private members, screen input, or existing-diagram mutation is used.
 */
@SuppressWarnings({"deprecation", "rawtypes", "unchecked"})
public final class ViewCreationAdapter {
    public Map<String, Object> preview(Project project, ViewCreationPlan plan) {
        ModelEdits.requireIdle(project); Prepared before = prepare(project, plan);
        return report(plan, before, List.of(), false);
    }
    public Map<String, Object> apply(Project project, ViewCreationPlan plan) {
        Editing editing = ModelEdits.requireIdle(project); Prepared before = prepare(project, plan);
        CompositeCommand previous = editing.getCommandForUndo(); String command = "Create Glue views " + UUID.randomUUID();
        List<Map<String, Object>> created = new ArrayList<>();
        Map<String, Set<String>> requiredSymbols = new LinkedHashMap<>();
        try {
            editing.execute(command, () -> {
                CompositeCommand active = editing.getCommandForAppending();
                if (active == null) { throw problem("No active diagram-creation editing command"); }
                for (Resolved row : before.rows()) {
                    ViewUsage view = Diagrams.createViewUsage(row.owner(), row.definition());
                    view.setDeclaredName(row.spec().name());
                    Diagram diagram = Diagrams.createDiagram(view, row.definition(), false, false, false, false);
                    if (diagram == null) { throw problem("Native diagram creation returned no diagram"); }
                    var creator = PresentationElementCreatorFactories.create(diagram);
                    if (creator == null) { throw problem("No native symbol creator for this diagram type"); }
                    creator.getConfig().setUseExistingSymbols(false).setCreateAdditionalPathElements(false)
                            .setSelectCreated(false).setUseDefaultShapeSize(false).setDisplayPathsRecursively(false);
                    Map<String, PresentationElement> symbols = new LinkedHashMap<>();
                    Set<String> symbolsToVerify = new java.util.LinkedHashSet<>();
                    for (ViewCreationPlan.Node node : row.spec().nodes()) {
                        PresentationElement symbol = creator.addSymbolIntoDiagram(before.index().get(node.elementId()), false, active,
                                new Point(node.x(), node.y()));
                        if (!(symbol instanceof ShapeElement shape)) {
                            throw problem("No native shape was created for node " + node.key());
                        }
                        shape.setBounds(new Rectangle(node.x(), node.y(), node.width(), node.height()));
                        symbols.put(node.key(), shape); symbolsToVerify.add(shape.getID());
                    }
                    int dependencies = 0;
                    for (ViewCreationPlan.Edge edge : row.spec().edges()) {
                        Element relationship;
                        if (edge.elementId() == null) {
                            Dependency dependency = ElementsFactory.get(project).createDependency();
                            dependency.setOwningRelatedElement(view);
                            dependency.getClient().add((Element) symbols.get(edge.source()).getModelElement());
                            dependency.getSupplier().add((Element) symbols.get(edge.target()).getModelElement());
                            if (!edge.name().isEmpty()) { dependency.setDeclaredName(edge.name()); }
                            relationship = dependency; dependencies++;
                        } else { relationship = before.index().get(edge.elementId()); }
                        PresentationElement path = creator.createPathElement(relationship, symbols.get(edge.source()),
                                symbols.get(edge.target()), active);
                        if (path == null) { throw problem("Native connector creation returned no path"); }
                        symbolsToVerify.add(path.getID());
                    }
                    requiredSymbols.put(id(view), Set.copyOf(symbolsToVerify));
                    verifyProtected(project, before);
                    created.add(Map.of("view_id", id(view), "name", row.spec().name(), "nodes", symbols.size(),
                            "edges", row.spec().edges().size(), "new_dependencies", dependencies));
                }
            });
            CompositeCommand head = editing.getCommandForUndo();
            if (head == null || head == previous || !command.equals(head.getName())) {
                throw problem("New views were not recorded as one undo command");
            }
            verifyProtected(project, before);
            Map<String, Map<String, String>> actual = presentations(project);
            for (var row : requiredSymbols.entrySet()) {
                if (!actual.containsKey(row.getKey()) || !actual.get(row.getKey()).keySet().containsAll(row.getValue())) {
                    throw problem("New view is missing one or more requested native symbols or connections");
                }
            }
            Map<String, Object> result = report(plan, before, created, true); result.put("undo_command", command); result.put("native_contents_verified", true);
            return result;
        } catch (RuntimeException | LinkageError failure) {
            try {
                CompositeCommand head = editing.getCommandForUndo();
                if (head != null && head != previous && command.equals(head.getName()) && !editing.isBusy()) { editing.undo(); }
                verifyProtected(project, before);
                if (!presentations(project).keySet().equals(before.diagrams().keySet())) {
                    throw problem("New diagram rollback could not be confirmed");
                }
            } catch (RuntimeException rollback) {
                failure.addSuppressed(rollback);
                throw new IllegalStateException("View creation failed; rollback could not be confirmed. Leave the project unsaved.", failure);
            }
            throw new IllegalStateException("View creation failed; existing model and diagram state were verified. " + failure.getClass().getSimpleName() + ": " + failure.getMessage(), failure);
        }
    }
    private static Prepared prepare(Project project, ViewCreationPlan plan) {
        requirePinned(PresentationElementCreatorFactories.class); requirePinned(Diagrams.class);
        Map<String, Object> primary = Json.object(ProjectUsageInventory.capture(project).get("primary"));
        plan.inspectProject(String.valueOf(primary.get("project_id")), String.valueOf(primary.get("version")), String.valueOf(primary.get("save_id")));
        Index index = new Index(project); List<Resolved> rows = new ArrayList<>();
        for (ViewCreationPlan.View spec : plan.views()) {
            Element candidate = index.get(spec.ownerId());
            if (!(candidate instanceof Namespace owner) || !spec.ownerQualifiedName().equals(owner.getQualifiedName())
                    || ProjectUtilities.isElementInAttachedProject(owner) || !owner.isEditable()) {
                throw problem("Expected an editable primary-project owner: " + spec.ownerQualifiedName());
            }
            if (owner.getOwnedRelationship().stream().filter(link -> !link.isImplied())
                    .flatMap(link -> link.getOwnedRelatedElement().stream()).anyMatch(e -> spec.name().equals(e.getDeclaredName()))) {
                throw problem("A member already has the new view name: " + spec.name());
            }
            Element template = index.get(spec.typeSourceViewId());
            if (!(template instanceof ViewUsage source)) { throw problem("type_source_view_id must identify an existing view"); }
            ViewDefinition definition = Diagrams.getViewDefinition(source);
            if (definition == null) { throw problem("The source view has no native ViewDefinition"); }
            for (ViewCreationPlan.Node node : spec.nodes()) { index.get(node.elementId()); }
            for (ViewCreationPlan.Edge edge : spec.edges()) { if (edge.elementId() != null) { index.get(edge.elementId()); } }
            rows.add(new Resolved(spec, owner, definition));
        }
        return new Prepared(index, rows, index.signatures, presentations(project));
    }
    private static void requirePinned(Class<?> type) {
        String location = type.getProtectionDomain().getCodeSource().getLocation().toString();
        if (!location.endsWith("-" + ViewCreationPlan.SDK_BUILD + ".jar")) {
            throw problem("Presentation adapter requires installed SDK build " + ViewCreationPlan.SDK_BUILD);
        }
    }
    private static void verifyProtected(Project project, Prepared before) {
        Index now = new Index(project);
        for (var row : before.signatures().entrySet()) {
            if (!row.getValue().equals(now.signatures.get(row.getKey()))) { throw problem("An existing model element changed: " + row.getKey()); }
        }
        Map<String, Map<String, String>> diagrams = presentations(project);
        for (var row : before.diagrams().entrySet()) {
            if (!row.getValue().equals(diagrams.get(row.getKey()))) { throw problem("An existing diagram changed: " + row.getKey()); }
        }
    }
    private static Map<String, Map<String, String>> presentations(Project project) {
        Map<String, Map<String, String>> result = new LinkedHashMap<>();
        for (var diagram : Diagrams.getDiagrams(project)) {
            Map<String, String> symbols = new LinkedHashMap<>();
            for (var symbol : diagram.collectPresentationElementsRecursively()) {
                var element = symbol.getModelElement();
                symbols.put(symbol.getID(), symbol.getClass().getName() + "|" + (element == null ? "" : element.getLocalID())
                        + "|" + symbol.getBounds());
            }
            result.put(id(diagram.getKerMLElement()), Map.copyOf(symbols));
        }
        return Map.copyOf(result);
    }
    private static Map<String, Object> report(ViewCreationPlan plan, Prepared before, List<Map<String, Object>> created, boolean applied) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-view-create-report-v1"); result.put("valid", true);
        result.put("description", plan.description()); result.put("phase", applied ? "applied" : "preview");
        result.put("applied", applied); result.put("views_requested", plan.views().size()); result.put("created_views", created);
        result.put("changes", plan.views().stream().map(view -> Map.of("qualified_name", view.ownerQualifiedName() + "::" + view.name(),
                "kind", "new view", "expected_type", "new view", "desired_type", "same view type as " + view.typeSourceViewId(),
                "changed", true, "nodes", view.nodes().size(), "edges", view.edges().size())).toList());
        result.put("existing_diagrams_preserved", before.diagrams().size()); result.put("existing_model_elements_preserved", before.signatures().size());
        result.put("sdk_build", plan.sdkBuild()); result.put("uses_version_pinned_vendor_internal_api", true);
        result.put("native_visual_acceptance_required", true); result.put("save_required", applied);
        return result;
    }
    private static String id(Element element) { String id = element.getElementId(); return id == null || id.isBlank() ? element.getLocalID() : id; }
    private static IllegalArgumentException problem(String message) { return new IllegalArgumentException(message); }
    private record Resolved(ViewCreationPlan.View spec, Namespace owner, ViewDefinition definition) { }
    private record Prepared(Index index, List<Resolved> rows, Map<String, String> signatures,
                            Map<String, Map<String, String>> diagrams) { }
    private static void walk(List<? extends Element> roots, java.util.function.Consumer<Element> visit) {
        ArrayDeque<Element> pending = new ArrayDeque<>(roots);
        Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        while (!pending.isEmpty()) {
            Element value = pending.removeLast();
            if (value instanceof Relationship link && link.isImplied() || !seen.add(value)) { continue; }
            visit.accept(value);
            for (Relationship child : value.getOwnedRelationship()) { if (!child.isImplied()) { pending.add(child); } }
            if (value instanceof Relationship link) { pending.addAll(link.getOwnedRelatedElement()); }
        }
    }
    private static final class Index {
        final Project project;
        final Map<String, Element> elements = new LinkedHashMap<>();
        final Map<String, String> signatures = new LinkedHashMap<>();
        boolean librariesLoaded;
        Index(Project project) {
            this.project = project;
            walk(RootNamespaces.getRoots(project.getPrimaryProject()), element -> {
                remember(element);
                Element owner = element instanceof Relationship link ? link.getOwningRelatedElement() : element.getOwner();
                signatures.put(id(element), element.getClass().getName() + "|" + (owner == null ? "" : id(owner)) + "|" + element.getDeclaredName());
            });
        }
        void remember(Element element) {
            String identity = id(element); Element previous = elements.putIfAbsent(identity, element);
            if (previous != null && previous != element) { throw problem("Ambiguous element ID " + identity); }
        }
        Element get(String identity) {
            Element element = elements.get(identity);
            if (element == null && !librariesLoaded) {
                librariesLoaded = true;
                walk(RootNamespaces.getAllRoots(project), this::remember);
                element = elements.get(identity);
            }
            if (element == null) { throw problem("Missing element ID " + identity); }
            return element;
        }
    }
}
