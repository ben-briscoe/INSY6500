package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.kerml.model.FeatureValues;
import com.dassault_systemes.modeler.kerml.model.Features;
import com.dassault_systemes.modeler.kerml.model.LiteralExpressions;
import com.dassault_systemes.modeler.kerml.model.Multiplicities;
import com.dassault_systemes.modeler.kerml.model.ReferenceSubsettings;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.SequenceExpressions;
import com.dassault_systemes.modeler.kerml.model.Types;
import com.dassault_systemes.modeler.kerml.model.kerml.Documentation;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.Expression;
import com.dassault_systemes.modeler.kerml.model.kerml.Feature;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureReferenceExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.Import;
import com.dassault_systemes.modeler.kerml.model.kerml.LiteralExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.LibraryPackage;
import com.dassault_systemes.modeler.kerml.model.kerml.Membership;
import com.dassault_systemes.modeler.kerml.model.kerml.Multiplicity;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.dassault_systemes.modeler.kerml.model.kerml.OperatorExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.Specialization;
import com.dassault_systemes.modeler.kerml.model.kerml.Type;
import com.dassault_systemes.modeler.sysml.model.sysml.PartDefinition;
import com.dassault_systemes.modeler.sysml.model.sysml.PartUsage;
import com.nomagic.magicdraw.core.Project;
import com.nomagic.magicdraw.core.ProjectUtilities;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.function.Consumer;

import org.radiance.glue.cameo.Bindings;
import org.radiance.glue.cameo.Json;
import org.radiance.glue.cameo.SemanticSnapshot;

/** Direct, read-only 2026x Refresh1 public semantic API adapter.
 * No reflection, textual parsing, binary storage access or GUI automation.
 * API calls are documented at https://jdocs.nomagic.com/2026xRefresh1/ .
 */
public final class Refresh1SemanticAdapter {
    private final Bindings bindings;
    private final Consumer<String> progress;
    private final Map<String, Object> capturedProjectUsage;
    private final Map<String, Draft> occurrences = new LinkedHashMap<>();
    private final Set<String> usedTypes = new LinkedHashSet<>();
    private final Set<String> externalResources = new LinkedHashSet<>();
    private long lastProgress;

    public Refresh1SemanticAdapter(Bindings bindings) { this(bindings, message -> { }); }

    public Refresh1SemanticAdapter(Bindings bindings, Consumer<String> progress) {
        this(bindings, progress, null);
    }

    /** Project/presentation metadata may be captured on the UI thread before read-only model traversal. */
    public Refresh1SemanticAdapter(Bindings bindings, Consumer<String> progress, Map<String, Object> projectUsage) {
        this.bindings = bindings;
        this.progress = Objects.requireNonNull(progress);
        this.capturedProjectUsage = projectUsage;
    }

    public SemanticSnapshot.Snapshot capture(Project project, PartUsage selected) {
        occurrences.clear(); usedTypes.clear(); externalResources.clear();
        lastProgress = 0;
        Draft root = selected == null ? null : occurrence(selected, null, 0);
        SemanticSnapshot.Node node = root == null ? null : finish(root);
        Map<String, Object> inventory = inventory(project);
        if (root != null) {
            inventory.put("selected_instance_id", root.id);
            List<Map<String, Object>> instances = new ArrayList<>();
            instanceInventory(node, instances);
            inventory.put("instances", instances);
        }
        return new SemanticSnapshot.Snapshot(node, inventory);
    }

    private void progress(String phase, int count) {
        if (count != 1 && count % 32 != 0) { return; }
        long now = System.nanoTime();
        if (count == 1 || now - lastProgress >= 100_000_000L) {
            progress.accept(phase + ": " + count);
            lastProgress = now;
        }
    }

    /** Paint cooperative feedback without leaving the supported native-read thread. */
    private void pulse(String phase) {
        long now = System.nanoTime();
        if (lastProgress == 0 || now - lastProgress >= 100_000_000L) {
            lastProgress = now; progress.accept(phase);
        }
    }

    private static void instanceInventory(SemanticSnapshot.Node node, List<Map<String, Object>> result) {
        result.add(Map.of("id", node.id(), "element_id", node.elementId(), "name", node.name(),
                "types", node.types(), "values", node.values(), "references", node.references()));
        for (SemanticSnapshot.Node child : node.children()) { instanceInventory(child, result); }
    }

    private static String identity(Element element) {
        String id = element.getElementId();
        if (id == null || id.isBlank()) { id = element.getLocalID(); }
        if (id == null || id.isBlank()) { throw problem(element, "No persistent semantic identity is available"); }
        return id;
    }

    private static IllegalArgumentException problem(Element element, String message) {
        return new IllegalArgumentException(message + " [" + element.getQualifiedName() + "; " + element.getLocalID() + "]");
    }

    private static void addType(Type type, List<Type> result, Set<String> seen) {
        if (!seen.add(identity(type))) { return; }
        result.add(type);
        for (Specialization specialization : type.getOwnedSpecialization()) {
            if (specialization.getGeneral() != null) { addType(specialization.getGeneral(), result, seen); }
        }
        // Include effective/implied specialization exposed by the supported API.
        for (Type inherited : type.allSupertypes()) { addType(inherited, result, seen); }
    }

    private List<Type> types(PartUsage usage) {
        List<Type> result = new ArrayList<>();
        Set<String> seen = new LinkedHashSet<>();
        for (Type type : usage.getType()) { addType(type, result, seen); }
        if (result.isEmpty()) { throw problem(usage, "The part has no resolved type"); }
        Type selected = null;
        for (Type type : result) {
            Bindings.Definition definition = bindings.definition(type.getQualifiedName());
            if (definition != null && definition.role().equals("model")) {
                if (selected == null) { selected = type; }
                else if (!Types.specializes(selected, type) && !Types.specializes(type, selected)) {
                    throw problem(usage, "Multiple unrelated native model bindings are inherited");
                }
            }
        }
        return result;
    }

    private static Feature effectiveFeature(Type context, String name) {
        Map<String, Feature> matches = new LinkedHashMap<>();
        for (Feature feature : context.getFeature()) {
            if (!name.equals(feature.effectiveName())) { continue; }
            Feature redefining = Features.getRedefiningFeatureInType(feature, context);
            Feature effective = redefining == null ? feature : redefining;
            matches.put(identity(effective), effective);
        }
        if (matches.size() > 1) { throw problem(context, "Ambiguous inherited feature: " + name); }
        return matches.isEmpty() ? null : matches.values().iterator().next();
    }

    private Draft occurrence(PartUsage usage, Draft parent, int depth) {
        if (depth > 128 || occurrences.size() >= 100000) { throw problem(usage, "Instance expansion exceeds supported limits"); }
        Multiplicity multiplicity = Multiplicities.getOwnedOrInheritedMultiplicity(usage);
        if (multiplicity != null && !Multiplicities.isExactlyOne(multiplicity)) {
            throw problem(usage, "Owned part multiplicity must resolve to one; declare individual instances instead of guessing bulk counts");
        }
        if (usage.isAbstract()) { throw problem(usage, "An abstract part is not an executable instance"); }
        pulse("Resolving component types: " + occurrences.size());
        List<Type> types = types(usage);
        List<String> qualifiedTypes = types.stream().map(Type::getQualifiedName).toList();
        Bindings.Effective binding;
        try { binding = bindings.effective(qualifiedTypes); }
        catch (IllegalArgumentException failure) {
            throw new IllegalArgumentException(problem(usage, failure.getMessage()).getMessage(), failure);
        }
        String segment = URLEncoder.encode(identity(usage), StandardCharsets.UTF_8);
        Draft draft = new Draft(usage, parent == null ? segment : parent.id + "/" + segment,
                parent, qualifiedTypes);
        if (occurrences.putIfAbsent(draft.id, draft) != null) { throw problem(usage, "Duplicate instance occurrence"); }
        progress("Reading component instances", occurrences.size());
        usedTypes.addAll(qualifiedTypes);
        for (String name : binding.forbiddenInputs().keySet()) {
            Feature feature = effectiveFeature(usage, name);
            if (feature == null) { continue; }
            Type owner = feature.getOwningType();
            String reason = binding.forbiddenAssignmentReason(name, identity(usage),
                    owner == null ? "" : identity(owner),
                    FeatureValues.getOwnedFeatureValueExpression(feature) != null);
            if (reason != null) {
                throw problem(feature, "Input is unavailable on this native type: " + name + " (" + reason + ")");
            }
        }
        for (String name : binding.inputs().keySet()) {
            pulse("Reading component inputs: " + occurrences.size() + " / " + name);
            Feature feature = effectiveFeature(usage, name);
            if (feature == null) { throw problem(usage, "Bound input feature is missing: " + name); }
            Expression expression = FeatureValues.getValueExpression(feature);
            if (expression != null) { draft.values.put(name, literalValue(expression, usage, feature)); }
        }
        for (String name : binding.forbiddenReferences().keySet()) {
            Feature feature = effectiveFeature(usage, name);
            if (feature == null) { continue; }
            Type owner = feature.getOwningType();
            String reason = binding.forbiddenReferenceAssignmentReason(name, identity(usage),
                    owner == null ? "" : identity(owner),
                    FeatureValues.getOwnedFeatureValueExpression(feature) != null
                            || feature.getOwnedReferenceSubsetting() != null);
            if (reason != null) {
                throw problem(feature, "Reference is unavailable on this native type: " + name + " (" + reason + ")");
            }
        }
        for (String name : binding.references().keySet()) {
            pulse("Reading component references: " + occurrences.size() + " / " + name);
            Feature feature = effectiveFeature(usage, name);
            if (feature == null) { throw problem(usage, "Bound reference feature is missing: " + name); }
            List<Feature> targets = new ArrayList<>();
            Expression expression = FeatureValues.getValueExpression(feature);
            if (expression != null) { referenceValues(expression, usage, targets); }
            else {
                Feature referenced = ReferenceSubsettings.getReferenced(feature);
                if (referenced != null) { targets.add(referenced.getFeatureTarget()); }
            }
            if (!targets.isEmpty()) { draft.references.put(name, targets); }
        }
        Set<String> included = new LinkedHashSet<>();
        for (Feature raw : usage.getFeature()) {
            pulse("Reading component structure: " + occurrences.size());
            Feature overridden = Features.getRedefiningFeatureInType(raw, usage);
            Feature feature = overridden == null ? raw : overridden;
            if (!(feature instanceof PartUsage part) || !part.isComposite() || !included.add(identity(part))) { continue; }
            // The base collection declaration is a slot, not an implicitly
            // instantiated Object/System with a guessed count/default value.
            Type owner = part.getOwningType();
            if (binding.children().equals(part.effectiveName()) && owner != usage
                    && owner != null && bindings.definition(owner.getQualifiedName()) != null) { continue; }
            List<Type> childTypes = types(part);
            boolean displayInterface = childTypes.stream().map(Type::getQualifiedName).map(bindings::definition)
                    .anyMatch(definition -> definition != null && definition.role().equals("display-interface"));
            boolean nativeChild = childTypes.stream().map(Type::getQualifiedName).map(bindings::definition)
                    .anyMatch(definition -> definition != null && (definition.role().equals("model")
                            || definition.role().equals("transparent-assembly")));
            if (displayInterface && !nativeChild) { continue; }
            // Standard features such as Item::subparts describe SysML semantics;
            // they do not instantiate additional hardware in every user part.
            // Preserve explicit mappings and user-owned/redefined features.
            if (!nativeChild && owner != null && owner != usage && standardOwner(owner)) { continue; }
            boolean resource = childTypes.stream().map(Type::getQualifiedName).map(bindings::definition)
                    .anyMatch(definition -> definition != null && definition.role().equals("resource"));
            if (resource) {
                if (!nativeChild && bindings.externalInputs(childTypes.stream().map(Type::getQualifiedName).toList()) != null) {
                    // The lightweight inventory records the explicit file/consumer link.
                    // Its verified values are resolved into the detached request after capture.
                    externalResources.add(identity(part));
                    continue;
                }
                throw problem(part, "Resource parts require an explicit native input/resource-role binding; they are not native children");
            }
            draft.children.add(occurrence(part, draft, depth + 1));
        }
        return draft;
    }

    private static Object literalValue(Expression expression, Element context, Feature feature) {
        if (expression instanceof LiteralExpression literal) { return checkedLiteral(literal, feature); }
        if (!expression.isModelLevelEvaluable()) { throw problem(feature, "Unresolved input expression; no value was guessed"); }
        List<Element> values = expression.evaluate(context);
        if (values.isEmpty()) { throw problem(feature, "Expression did not resolve to a value"); }
        List<Object> result = new ArrayList<>();
        for (Element value : values) {
            if (!(value instanceof LiteralExpression literal)) {
                throw problem(feature, "Evaluator returned a nonliteral/quantity object without a supported native unit mapping");
            }
            result.add(checkedLiteral(literal, feature));
        }
        return result.size() == 1 ? result.get(0) : result;
    }

    private static Object checkedLiteral(LiteralExpression literal, Feature feature) {
        Object value = LiteralExpressions.getValue(literal);
        if (!(value instanceof String) && !(value instanceof Number) && !(value instanceof Boolean)) {
            throw problem(feature, "Unsupported or unresolved literal value");
        }
        if (value instanceof Number number && !Double.isFinite(number.doubleValue())) {
            throw problem(feature, "Input numbers must be finite");
        }
        return value;
    }

    private static void referenceValues(Expression expression, Element context, List<Feature> result) {
        for (Expression member : InstanceConfigurationUpdateAdapter.sequence(expression)) {
            if (member instanceof FeatureReferenceExpression reference) {
                Feature target = reference.getReferent();
                if (target == null) { throw problem(member, "Unresolved reference"); }
                result.add(target.getFeatureTarget());
                continue;
            }
            if (!member.isModelLevelEvaluable()) { throw problem(member, "Unresolved reference expression"); }
            List<Element> evaluated = member.evaluate(context);
            if (evaluated.isEmpty()) { throw problem(member, "Reference expression resolved to no target"); }
            for (Element target : evaluated) {
                if (!(target instanceof Feature feature)) { throw problem(member, "Reference did not resolve to a part occurrence"); }
                result.add(feature.getFeatureTarget());
            }
        }
    }

    private SemanticSnapshot.Node finish(Draft draft) {
        List<SemanticSnapshot.Node> children = draft.children.stream().map(this::finish).toList();
        Map<String, List<String>> references = new LinkedHashMap<>();
        for (Map.Entry<String, List<Feature>> entry : draft.references.entrySet()) {
            references.put(entry.getKey(), entry.getValue().stream().map(target -> resolve(draft, target)).toList());
        }
        return new SemanticSnapshot.Node(draft.id, identity(draft.element),
                draft.element.effectiveName() == null ? "" : draft.element.effectiveName(), draft.types,
                draft.values, references, children);
    }

    private String resolve(Draft source, Feature target) {
        String targetId = identity(target);
        for (Draft scope = source; scope != null; scope = scope.parent) {
            List<Draft> matches = new ArrayList<>();
            for (Draft candidate : occurrences.values()) {
                if (identity(candidate.element).equals(targetId)
                        && (candidate.id.equals(scope.id) || candidate.id.startsWith(scope.id + "/"))) { matches.add(candidate); }
            }
            if (matches.size() == 1) { return matches.get(0).id; }
            if (matches.size() > 1) { throw problem(source.element, "Reference is ambiguous across repeated occurrences: " + target.getQualifiedName()); }
        }
        throw problem(source.element, "Reference target lies outside the selected instance: " + target.getQualifiedName());
    }

    private Map<String, Object> inventory(Project project) {
        Map<String, Map<String, Object>> libraries = new LinkedHashMap<>();
        Map<String, String> typeLibraries = new LinkedHashMap<>();
        for (Map<String, Object> manifest : bindings.manifests()) {
            String id = Json.string(manifest.get("library_id"));
            libraries.put(id, new LinkedHashMap<>(Map.of("library_id", id, "version", manifest.get("version"),
                    "version_source", "binding-manifest", "classification", "glue", "element_id", "",
                    "definitions", new ArrayList<Map<String, Object>>())));
            for (Object value : Json.array(manifest.get("definitions"))) {
                pulse("Reading native library bindings...");
                typeLibraries.put(Json.string(Json.object(value).get("sysml_type")), id);
            }
        }
        Set<String> seen = new LinkedHashSet<>();
        List<Map<String, Object>> roots = new ArrayList<>();
        for (Namespace root : RootNamespaces.getAllRoots(project)) {
            roots.add(Map.of("element_id", identity(root), "name", String.valueOf(root.getQualifiedName())));
            collect(root, identity(root), seen, libraries, typeLibraries);
        }
        Map<String, Object> result = new LinkedHashMap<>(Map.of("schema", "glue-cameo-semantic-snapshot-v1",
                "libraries", new ArrayList<>(libraries.values()), "roots", roots,
                "coverage", "all-public-root-namespaces-and-transitive-imports"));
        progress.accept("Reading project and library revisions...");
        result.put("project_usage", capturedProjectUsage == null ? ProjectUsageInventory.capture(project) : capturedProjectUsage);
        progress.accept("Reading model reference expressions...");
        result.put("expression_references", ExpressionReferenceUpdateAdapter.inventory(project));
        progress.accept("Reading instance inputs and file links...");
        result.put("instance_configuration_inventory", InstanceConfigurationUpdateAdapter.inventory(project, progress));
        result.put("selected_external_input_resource_ids", List.copyOf(externalResources));
        return result;
    }

    private static LibraryPackage standardLibrary(Element element) {
        Set<String> visited = new LinkedHashSet<>();
        for (Element owner = element; owner != null && visited.add(identity(owner)); owner = owner.getOwner()) {
            if (owner instanceof LibraryPackage library && library.isStandard()) { return library; }
        }
        return null;
    }

    private static boolean standardOwner(Element element) {
        if (standardLibrary(element) != null) { return true; }
        var project = ProjectUtilities.getProjectFor(element);
        return project != null && ProjectUtilities.isStandardSystemProfile(project);
    }

    @SuppressWarnings("unchecked")
    private void collect(Element element, String rootId, Set<String> seen,
            Map<String, Map<String, Object>> libraries, Map<String, String> typeLibraries) {
        if (!seen.add(identity(element))) { return; }
        progress("Reading model elements", seen.size());
        if (element instanceof PartDefinition definition) {
            String name = definition.getQualifiedName() == null ? "" : definition.getQualifiedName();
            Namespace owningRoot = RootNamespaces.getRootNamespace(definition);
            Namespace libraryNamespace = definition.libraryNamespace();
            LibraryPackage standardPackage = standardLibrary(definition);
            if (standardPackage != null) { libraryNamespace = standardPackage; }
            String ownerId = libraryNamespace != null ? identity(libraryNamespace)
                    : owningRoot == null ? rootId : identity(owningRoot);
            var ownerProject = ProjectUtilities.getProjectFor(definition);
            boolean systemProfile = ownerProject != null && ProjectUtilities.isStandardSystemProfile(ownerProject);
            boolean standard = standardPackage != null || systemProfile;
            String libraryId = typeLibraries.getOrDefault(name, (standard ? "standard:" : "unmapped:") + ownerId);
            Map<String, Object> library = libraries.computeIfAbsent(libraryId, key -> new LinkedHashMap<>(Map.of(
                    "library_id", key, "version", "", "element_id", ownerId,
                    "classification", standard ? "non-glue" : "unmapped", "standard_library", standard,
                    "definitions", new ArrayList<Map<String, Object>>())));
            if (standard && !typeLibraries.containsKey(name)) {
                library.put("classification_source", standardPackage != null
                        ? "kerml-standard-library" : "cameo-standard-system-profile");
            }
            if (String.valueOf(library.get("element_id")).isEmpty()) { library.put("element_id", ownerId); }
            pulse("Reading component definitions: " + seen.size());
            List<String> bases = definition.getOwnedSpecialization().stream()
                    .map(Specialization::getGeneral).filter(type -> type != null).map(Type::getQualifiedName).toList();
            List<String> features = definition.getFeature().stream().map(Feature::effectiveName)
                    .filter(value -> value != null).distinct().toList();
            ((List<Map<String, Object>>) library.get("definitions")).add(Map.of("sysml_type", name,
                    "element_id", identity(definition), "bases", bases, "features", features,
                    "owned_reference_features", ownedReferences(definition),
                    "owned_documentation", ownedDocumentation(definition),
                    "features_include_inherited", true, "used_in_composition", usedTypes.contains(name)));
        }
        for (Element owned : element.getOwnedElement()) { collect(owned, rootId, seen, libraries, typeLibraries); }
        if (element instanceof Namespace namespace) {
            for (Import imported : namespace.getOwnedImport()) {
                if (imported.getImportedElement() != null) {
                    collect(imported.getImportedElement(), rootId, seen, libraries, typeLibraries);
                }
            }
            for (Membership member : namespace.getImportedMembership()) {
                if (member.getMemberElement() != null) { collect(member.getMemberElement(), rootId, seen, libraries, typeLibraries); }
            }
        }
    }

    private static List<Map<String, Object>> ownedDocumentation(PartDefinition definition) {
        List<Map<String, Object>> result = new ArrayList<>();
        for (Element member : definition.getOwnedMember()) {
            if (member instanceof Documentation documentation && documentation.getOwningNamespace() == definition
                    && documentation.getAnnotatedElement().size() == 1
                    && documentation.getAnnotatedElement().get(0) == definition) {
                result.add(Map.of("element_id", identity(documentation), "owner_id", identity(definition),
                        "body", documentation.getBody() == null ? "" : documentation.getBody()));
            }
        }
        return result;
    }

    private static List<Map<String, Object>> ownedReferences(PartDefinition definition) {
        List<Map<String, Object>> result = new ArrayList<>();
        for (Feature feature : definition.getOwnedFeature()) {
            if (!(feature instanceof PartUsage part) || !part.isReference()
                    || part.getOwningDefinition() != definition || part.getOwningType() != definition) { continue; }
            List<Map<String, Object>> typings = new ArrayList<>();
            for (var typing : part.getOwnedTyping()) {
                Type type = typing.getType();
                typings.add(Map.of("element_id", identity(typing), "is_implied", typing.isImplied(),
                        "type_qualified_name", type == null || type.getQualifiedName() == null
                                ? "" : type.getQualifiedName()));
            }
            result.add(Map.of("element_id", identity(part),
                    "qualified_name", part.getQualifiedName() == null ? "" : part.getQualifiedName(),
                    "owner_element_id", identity(definition),
                    "owner_qualified_name", definition.getQualifiedName() == null ? "" : definition.getQualifiedName(),
                    "is_reference", part.isReference(), "declared_typings", typings));
        }
        return List.copyOf(result);
    }

    private static final class Draft {
        final PartUsage element;
        final String id;
        final Draft parent;
        final List<String> types;
        final Map<String, Object> values = new LinkedHashMap<>();
        final Map<String, List<Feature>> references = new LinkedHashMap<>();
        final List<Draft> children = new ArrayList<>();
        Draft(PartUsage element, String id, Draft parent, List<String> types) {
            this.element = element; this.id = id; this.parent = parent; this.types = types;
        }
    }
}
