package org.radiance.glue.cameo;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Properties;

/** Local executable/resource settings. Passwords, SSH keys and tokens are not stored here. */
public final class RuntimeSettings {
    public static final String[] KEYS = {
        "mode", "distribution", "glueConfig", "auditPython", "coreContractVersion",
        "workingDirectory", "manifests", "libraryPaths"
    };
    public static final String[] LABELS = {
        "Runtime (local or wsl)", "WSL distribution", "Glue configuration executable",
        "Audit Python executable", "Glue Core contract version", "Local working directory",
        "Local binding manifests (one file per line)", "Native library paths (one directory per line)"
    };
    private final Properties values = new Properties();

    public RuntimeSettings() {
        values.setProperty("mode", "local");
        values.setProperty("distribution", "");
        values.setProperty("glueConfig", "glue-config");
        values.setProperty("auditPython", "python3");
        values.setProperty("coreContractVersion", "2026.11.1");
        values.setProperty("workingDirectory", Path.of(System.getProperty("user.home"), ".glue", "cameo-export").toString());
        values.setProperty("manifests", "");
        values.setProperty("libraryPaths", "");
    }

    public static Path file() {
        return Path.of(System.getProperty("user.home"), ".glue", "cameo-foundation.properties");
    }

    /** Loading leaves incomplete defaults editable; validate before launching an operation. */
    public static RuntimeSettings load(Path path) throws IOException {
        RuntimeSettings settings = new RuntimeSettings();
        if (!Files.exists(path)) { return settings; }
        if (!Files.isRegularFile(path) || Files.size(path) > 1024 * 1024) {
            throw new IOException("Glue plugin settings must be a small regular file: " + path);
        }
        Properties input = new Properties();
        try (InputStream stream = Files.newInputStream(path)) { input.load(stream); }
        for (String key : KEYS) {
            if (input.containsKey(key)) { settings.set(key, input.getProperty(key)); }
        }
        return settings;
    }

    public String get(String key) {
        requireKey(key);
        return values.getProperty(key, "");
    }

    public void set(String key, String value) {
        requireKey(key);
        if (value == null) { throw new IllegalArgumentException("A value is required for " + key); }
        String normalized = value.replace("\r\n", "\n");
        boolean list = key.equals("manifests") || key.equals("libraryPaths");
        for (int i = 0; i < normalized.length(); i++) {
            char character = normalized.charAt(i);
            if (Character.isISOControl(character) && !(list && character == '\n')) {
                throw new IllegalArgumentException("Control characters are not allowed in " + key);
            }
        }
        values.setProperty(key, normalized.trim());
    }

    public List<String> lines(String key) {
        String value = get(key);
        List<String> result = new ArrayList<>();
        for (String line : value.split("\n")) {
            String item = line.trim();
            if (!item.isEmpty()) { result.add(item); }
        }
        return Collections.unmodifiableList(result);
    }

    public Path workingDirectory() { return Path.of(get("workingDirectory")); }

    public void validate() {
        if (!get("mode").equals("local") && !get("mode").equals("wsl")) {
            throw new IllegalArgumentException("Runtime mode must be local or wsl");
        }
        for (String key : List.of("glueConfig", "auditPython", "coreContractVersion", "workingDirectory")) {
            if (get(key).isBlank()) { throw new IllegalArgumentException("A value is required for " + key); }
        }
        if (!get("coreContractVersion").matches("[A-Za-z0-9][A-Za-z0-9_.+\\-]*")) {
            throw new IllegalArgumentException("A simple Glue Core contract version is required");
        }
        RuntimeLaunch.requireAbsolutePath(get("workingDirectory"));
        if (get("mode").equals("wsl")) {
            if (!get("distribution").matches("[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")) {
                throw new IllegalArgumentException("Choose an explicit WSL distribution name");
            }
            RuntimeLaunch.toWslPath(get("workingDirectory"), get("distribution"));
            requireNativeExecutable("glueConfig");
            requireNativeExecutable("auditPython");
        }
        for (String path : lines("manifests")) { RuntimeLaunch.requireAbsolutePath(path); }
        for (String path : lines("libraryPaths")) {
            RuntimeLaunch.requireAbsolutePath(path);
            if (get("mode").equals("wsl")) { RuntimeLaunch.toWslPath(path, get("distribution")); }
        }
    }

    public void requireManifests() {
        if (lines("manifests").isEmpty()) {
            throw new IllegalArgumentException("Configure at least one local Glue binding manifest");
        }
    }

    private void requireNativeExecutable(String key) {
        String executable = get(key);
        if (!executable.startsWith("/") || executable.startsWith("//")) {
            throw new IllegalArgumentException("Use an absolute executable path inside WSL for " + key);
        }
        RuntimeLaunch.requireAbsolutePath(executable);
    }

    public void save(Path path) throws IOException {
        validate();
        Path absolute = path.toAbsolutePath();
        Files.createDirectories(absolute.getParent());
        Path temporary = Files.createTempFile(absolute.getParent(), ".cameo-settings-", ".tmp");
        try {
            try (OutputStream stream = Files.newOutputStream(temporary)) {
                values.store(stream, "Glue Cameo local runtime paths. No credentials belong in this file.");
            }
            try {
                Files.move(temporary, absolute, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
            } catch (AtomicMoveNotSupportedException error) {
                Files.move(temporary, absolute, StandardCopyOption.REPLACE_EXISTING);
            }
        } finally { Files.deleteIfExists(temporary); }
    }

    public Map<String, String> snapshot() {
        Map<String, String> result = new LinkedHashMap<>();
        for (String key : KEYS) { result.put(key, get(key)); }
        return Collections.unmodifiableMap(result);
    }

    private static void requireKey(String key) {
        for (String candidate : KEYS) { if (candidate.equals(key)) { return; } }
        throw new IllegalArgumentException("Unknown Glue runtime setting: " + key);
    }
}
