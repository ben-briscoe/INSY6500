package org.radiance.glue.cameo;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

/** Argument-list-only local/WSL invocation of the native exporter and library audit. */
public final class RuntimeLaunch {
    private final RuntimeSettings settings;

    public RuntimeLaunch(RuntimeSettings settings) {
        settings.validate();
        this.settings = new RuntimeSettings();
        for (java.util.Map.Entry<String, String> entry : settings.snapshot().entrySet()) {
            this.settings.set(entry.getKey(), entry.getValue());
        }
    }

    private static void pathParts(String path) {
        if (path == null || path.isBlank()) { throw new IllegalArgumentException("A path is required"); }
        for (int i = 0; i < path.length(); i++) {
            if (Character.isISOControl(path.charAt(i))) {
                throw new IllegalArgumentException("Paths must not contain control characters");
            }
        }
        if (Arrays.asList(path.replace('\\', '/').split("/", -1)).contains("..")) {
            throw new IllegalArgumentException("Paths must not contain parent traversal");
        }
    }

    public static void requireAbsolutePath(String path) {
        pathParts(path);
        String normalized = path.replace('\\', '/');
        if (!normalized.startsWith("/") && !normalized.matches("^[A-Za-z]:/.*")) {
            throw new IllegalArgumentException("Use an absolute local or native-runtime path: " + path);
        }
    }

    /** Match the save chooser's XML filter before checking for an existing destination. */
    public static Path xmlOutputPath(Path selected) {
        String name = selected.getFileName().toString();
        return name.toLowerCase(Locale.ROOT).endsWith(".xml")
                ? selected : selected.resolveSibling(name + ".xml");
    }

    public static String toWslPath(String path, String distribution) {
        requireAbsolutePath(path);
        String normalized = path.replace('\\', '/');
        Matcher drive = Pattern.compile("^([A-Za-z]):/(.*)$").matcher(normalized);
        if (drive.matches()) {
            return "/mnt/" + drive.group(1).toLowerCase(Locale.ROOT) + "/" + drive.group(2);
        }
        for (String prefix : List.of("//wsl.localhost/", "//wsl$/")) {
            if (normalized.regionMatches(true, 0, prefix, 0, prefix.length())) {
                String rest = normalized.substring(prefix.length());
                int slash = rest.indexOf('/');
                if (slash <= 0 || !rest.substring(0, slash).equalsIgnoreCase(distribution)) {
                    throw new IllegalArgumentException("The selected file belongs to a different WSL distribution");
                }
                return rest.substring(slash);
            }
        }
        if (normalized.startsWith("/") && !normalized.startsWith("//")) { return normalized; }
        throw new IllegalArgumentException("Use a local drive path or a file in the configured WSL distribution");
    }

    public String nativePath(Path localPath) {
        return nativePath(localPath.toString());
    }

    public String nativePath(String localPath) {
        requireAbsolutePath(localPath);
        return settings.get("mode").equals("wsl")
                ? toWslPath(localPath, settings.get("distribution")) : localPath;
    }

    private List<String> executable(String key) {
        settings.validate();
        List<String> command = new ArrayList<>();
        if (settings.get("mode").equals("wsl")) {
            command.addAll(List.of("wsl.exe", "--distribution", settings.get("distribution"),
                    "--cd", nativePath(settings.workingDirectory()), "--exec"));
        }
        command.add(settings.get(key));
        return command;
    }

    public List<String> exportCommand(Path request, Path output, Path report) {
        List<String> command = executable("glueConfig");
        String nativeOutput = nativePath(output);
        // The native path may belong to WSL rather than this JVM's filesystem.
        int separator = Math.max(nativeOutput.lastIndexOf('/'), nativeOutput.lastIndexOf('\\'));
        int rootEnd = separator == 2 && nativeOutput.charAt(1) == ':' ? 3 : Math.max(1, separator);
        String simulationRoot = nativeOutput.substring(0, rootEnd);
        command.addAll(List.of("export", "--request", nativePath(request), "--output", nativeOutput,
                "--simulation-root", simulationRoot, "--report", nativePath(report),
                "--simple")); // Preserve the distinction between omitted and explicitly configured inputs.
        return Collections.unmodifiableList(command);
    }

    public List<String> catalogCommand(Path report) {
        return catalogCommand(report, List.of());
    }

    public List<String> catalogCommand(Path report, List<String> libraries) {
        List<String> command = executable("glueConfig");
        command.add("catalog");
        for (String path : settings.lines("libraryPaths")) {
            command.addAll(List.of("--library-path", nativePath(path)));
        }
        for (String library : libraries) {
            if (library == null || library.isBlank() || library.indexOf('\n') >= 0 || library.indexOf('\r') >= 0
                    || library.indexOf('\0') >= 0) {
                throw new IllegalArgumentException("A nonempty single-line library name is required");
            }
            command.addAll(List.of("--load-library", library));
        }
        command.addAll(List.of("--report", nativePath(report)));
        return Collections.unmodifiableList(command);
    }

    public List<String> auditCommand(Path catalog, Path snapshot, Path report) {
        settings.requireManifests();
        List<String> command = executable("auditPython");
        command.addAll(List.of("-m", "glue_cameo.audit"));
        for (String manifest : settings.lines("manifests")) {
            command.addAll(List.of("--manifest", nativePath(manifest)));
        }
        command.addAll(List.of("--catalog", nativePath(catalog), "--snapshot", nativePath(snapshot),
                "--core-contract-version", settings.get("coreContractVersion"), "--report", nativePath(report)));
        return Collections.unmodifiableList(command);
    }

    /** Captured files are ordinary configuration diagnostics, never authentication transcripts. */
    public Result run(List<String> command, Path stdout, Path stderr, long timeoutSeconds)
            throws IOException, InterruptedException {
        if (timeoutSeconds <= 0) { throw new IllegalArgumentException("A positive process timeout is required"); }
        if (command.isEmpty()) { throw new IllegalArgumentException("A command is required"); }
        for (String argument : command) {
            if (argument == null || argument.indexOf('\0') >= 0 || argument.indexOf('\r') >= 0
                    || argument.indexOf('\n') >= 0) {
                throw new IllegalArgumentException("Command arguments must not contain control characters");
            }
        }
        Path output = stdout.toAbsolutePath();
        Path errors = stderr.toAbsolutePath();
        if (output.normalize().equals(errors.normalize())) {
            throw new IllegalArgumentException("Use different files for standard output and standard error");
        }
        Files.createDirectories(settings.workingDirectory());
        Files.createDirectories(output.getParent());
        Files.createDirectories(errors.getParent());
        Process process = new ProcessBuilder(new ArrayList<>(command))
                .directory(settings.workingDirectory().toFile())
                .redirectOutput(output.toFile()).redirectError(errors.toFile()).start();
        try {
            if (!process.waitFor(timeoutSeconds, TimeUnit.SECONDS)) {
                terminate(process);
                throw new IOException("The Glue configuration operation timed out; diagnostics: " + errors);
            }
            return new Result(process.exitValue(), output, errors);
        } catch (InterruptedException error) {
            terminate(process);
            Thread.currentThread().interrupt();
            throw error;
        }
    }

    private static void terminate(Process process) {
        List<ProcessHandle> descendants = process.descendants().collect(Collectors.toList());
        Collections.reverse(descendants);
        for (ProcessHandle child : descendants) { child.destroy(); }
        process.destroy();
        for (ProcessHandle child : descendants) { if (child.isAlive()) { child.destroyForcibly(); } }
        if (process.isAlive()) { process.destroyForcibly(); }
        try { process.waitFor(5, TimeUnit.SECONDS); }
        catch (InterruptedException error) { Thread.currentThread().interrupt(); }
    }

    /** Immutable result, kept Java 11 compatible for SDK-independent contract testing. */
    public static final class Result {
        private final int exitCode;
        private final Path stdout;
        private final Path stderr;
        private Result(int exitCode, Path stdout, Path stderr) {
            this.exitCode = exitCode;
            this.stdout = stdout;
            this.stderr = stderr;
        }
        public int exitCode() { return exitCode; }
        public Path stdout() { return stdout; }
        public Path stderr() { return stderr; }
        public boolean successful() { return exitCode == 0; }
    }
}
