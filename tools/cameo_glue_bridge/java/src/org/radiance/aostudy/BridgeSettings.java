package org.radiance.aostudy;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Properties;

/** User-owned paths only. Authentication is delegated to local OpenSSH. */
final class BridgeSettings {
    static final String[] KEYS = {
        "distribution", "campaignCommand", "profile", "stateDirectory", "studyElement"
    };
    static final String[] LABELS = {
        "WSL distribution", "Unified Glue campaign command (absolute WSL path)",
        "WSL SSH/deployment profile", "WSL private console state directory", "Qualified SysML study element (text exports only)"
    };
    private final Properties values = new Properties();

    BridgeSettings() {
        String home = System.getProperty("glue.campaign.wsl.home",
                System.getProperty("ao.study.wsl.home", "/home/" + System.getProperty("user.name")));
        // Explicit legacy launch properties remain usable; a fresh install has
        // no dependency on a source checkout or a particular Glue application.
        String legacyRoot = System.getProperty("ao.study.root");
        String command = legacyRoot == null ? home + "/.local/bin/glue-campaign"
                : legacyRoot + "/build/release/bin/glue-campaign";
        String profile = legacyRoot == null ? home + "/.config/glue/campaign-profile.json"
                : legacyRoot + "/output/client-profile.json";
        values.setProperty("distribution", "Ubuntu-22.04");
        values.setProperty("campaignCommand", System.getProperty("glue.campaign.command",
                System.getProperty("ao.study.campaign.command", command)));
        values.setProperty("profile", System.getProperty("glue.campaign.profile", profile));
        values.setProperty("stateDirectory", home + "/.local/state/glue-campaigns");
        values.setProperty("studyElement", "");
    }

    static Path file() {
        return Path.of(System.getProperty("user.home"), ".ao-study-plugin", "settings.properties");
    }

    static boolean legacyTextExportEnabled() {
        return Boolean.getBoolean("glue.campaign.legacyTextExport");
    }

    static BridgeSettings load(Path path) throws IOException {
        BridgeSettings result = new BridgeSettings();
        if (Files.exists(path)) {
            if (!Files.isRegularFile(path) || Files.size(path) > 65536) {
                throw new IOException("Plugin settings must be a small regular file");
            }
            Properties input = new Properties();
            try (InputStream stream = Files.newInputStream(path)) { input.load(stream); }
            // Preserve existing preferences, including retired source/interpreter
            // fields, without using them to bypass the product's environment wrapper.
            result.values.putAll(input);
            for (String key : KEYS) {
                if (input.containsKey(key)) { result.set(key, input.getProperty(key)); }
            }
        }
        result.validate();
        return result;
    }

    String get(String key) { return values.getProperty(key); }
    void set(String key, String value) {
        if (value == null || (value.isBlank() && !key.equals("studyElement"))
                || value.indexOf('\n') >= 0 || value.indexOf('\r') >= 0
                || value.indexOf('\0') >= 0) {
            throw new IllegalArgumentException("A nonempty single-line value is required for " + key);
        }
        values.setProperty(key, value.trim());
    }

    void validate() {
        if (!get("distribution").matches("[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")) {
            throw new IllegalArgumentException("Use an explicit WSL distribution name");
        }
        if (!get("studyElement").isBlank()
                && !get("studyElement").matches("[A-Za-z_][A-Za-z0-9_]*(::([A-Za-z_][A-Za-z0-9_]*|'[^'\\r\\n]+'))+")) {
            throw new IllegalArgumentException("Choose an explicit qualified study element");
        }
        for (String key : KEYS) {
            if (key.equals("distribution") || key.equals("studyElement")) { continue; }
            String path = get(key);
            if (!path.startsWith("/") || path.indexOf(':') >= 0 || path.indexOf('\0') >= 0
                    || path.indexOf('\n') >= 0 || path.indexOf('\r') >= 0
                    || java.util.Arrays.asList(path.split("/")).contains("..")) {
                throw new IllegalArgumentException("Use an absolute WSL path without parent traversal for " + key);
            }
        }
    }

    String requireStudyElement() {
        validate();
        if (get("studyElement").isBlank()) {
            throw new IllegalArgumentException("Enter the qualified study element from the selected SysML export");
        }
        return get("studyElement");
    }

    void save(Path path) throws IOException {
        validate();
        Files.createDirectories(path.getParent());
        Path temporary = Files.createTempFile(path.getParent(), ".settings-", ".tmp");
        try {
            try (OutputStream stream = Files.newOutputStream(temporary)) {
                values.store(stream, "Glue campaign plugin paths. No passwords, keys or session tokens belong here.");
            }
            Files.move(temporary, path, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        } finally { Files.deleteIfExists(temporary); }
    }

    String sessionFile() { return get("stateDirectory") + "/console-session.json"; }
    String sessionProperties() { return get("stateDirectory") + "/console-session.properties"; }
    Map<String, String> snapshot() {
        Map<String, String> out = new LinkedHashMap<>();
        for (String key : KEYS) { out.put(key, get(key)); }
        return out;
    }
}
