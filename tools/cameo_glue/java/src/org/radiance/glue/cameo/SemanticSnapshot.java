package org.radiance.glue.cameo;

import java.util.List;
import java.util.Map;

/** SDK-independent values copied from the documented live semantic API. */
public final class SemanticSnapshot {
    private SemanticSnapshot() { }
    public record Node(String id, String elementId, String name, List<String> types,
            Map<String, Object> values, Map<String, List<String>> references, List<Node> children) { }
    public record Snapshot(Node selected, Map<String, Object> inventory) { }
}
