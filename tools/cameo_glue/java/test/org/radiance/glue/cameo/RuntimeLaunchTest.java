package org.radiance.glue.cameo;

import java.io.IOException;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

/** SDK-independent path, process-boundary and settings regression checks. */
public final class RuntimeLaunchTest {
    private static int checks = 0;

    private static void check(boolean condition, String message) {
        checks++;
        if (!condition) { throw new AssertionError(message); }
    }

    private static void rejected(Runnable operation, String message) {
        try {
            operation.run();
            throw new AssertionError(message);
        } catch (IllegalArgumentException expected) { checks++; }
    }

    private static RuntimeSettings local(Path directory) {
        RuntimeSettings settings = new RuntimeSettings();
        settings.set("workingDirectory", directory.toString());
        return settings;
    }

    private static RuntimeSettings wsl() {
        RuntimeSettings settings = new RuntimeSettings();
        settings.set("mode", "wsl");
        settings.set("distribution", "Ubuntu-22.04");
        settings.set("workingDirectory", "C:\\Users\\Ben Briscoe\\Documents\\Glue exports");
        settings.set("glueConfig", "/opt/glue/bin/glue-config");
        settings.set("auditPython", "/opt/glue/bin/python");
        settings.set("manifests", "C:\\Users\\Ben Briscoe\\Documents\\Glue bindings.json\n"
                + "\\\\wsl.localhost\\Ubuntu-22.04\\opt\\glue\\bindings\\power.json");
        settings.set("libraryPaths", "/opt/glue/lib\nC:\\Users\\Ben Briscoe\\custom models");
        return settings;
    }

    private static void testPathsAndCommands(Path directory) {
        RuntimeSettings settings = local(directory);
        settings.set("glueConfig", directory.resolve("bin/glue config; $literal & executable").toString());
        RuntimeLaunch launch = new RuntimeLaunch(settings);
        Path request = directory.resolve("request with spaces; & values.json");
        Path output = directory.resolve("output with spaces.xml");
        Path report = directory.resolve("native report.json");
        check(RuntimeLaunch.xmlOutputPath(directory.resolve("output with spaces")).equals(output),
                "An extensionless save choice becomes XML in the same directory");
        check(RuntimeLaunch.xmlOutputPath(output).equals(output), "An existing XML extension is retained");
        Path upperCase = directory.resolve("output.XML");
        check(RuntimeLaunch.xmlOutputPath(upperCase).equals(upperCase), "XML extension matching ignores case");
        List<String> command = launch.exportCommand(request, output, report);
        check(command.get(0).equals(settings.get("glueConfig")), "Executable must remain one argument");
        check(command.get(command.indexOf("--request") + 1).equals(request.toString()), "Request path stays one argument");
        check(command.get(command.indexOf("--output") + 1).equals(output.toString()), "Output path stays one argument");
        check(command.contains("--simple"), "Native export must preserve omitted input state");
        Path packagedOutput = directory.resolve("layout package/configuration.xml");
        List<String> packaged = launch.exportCommand(request, packagedOutput, report);
        check(packaged.get(packaged.indexOf("--simulation-root") + 1).equals(packagedOutput.getParent().toString()),
                "Relative simulation resources resolve beside the XML, not in the diagnostic directory");
        check(!command.contains("sh") && !command.contains("-c"), "No shell or command string is introduced");
        try {
            command.add("injected");
            throw new AssertionError("Commands must be immutable");
        } catch (UnsupportedOperationException expected) { checks++; }

        RuntimeSettings wslSettings = wsl();
        RuntimeLaunch remoteRuntime = new RuntimeLaunch(wslSettings);
        List<String> wslCommand = remoteRuntime.exportCommand(
                Path.of("C:\\Users\\Ben Briscoe\\request.json"),
                Path.of("C:\\Users\\Ben Briscoe\\output.xml"),
                Path.of("C:\\Users\\Ben Briscoe\\report.json"));
        check(wslCommand.subList(0, 7).equals(List.of("wsl.exe", "--distribution", "Ubuntu-22.04", "--cd",
                "/mnt/c/Users/Ben Briscoe/Documents/Glue exports", "--exec", "/opt/glue/bin/glue-config")),
                "WSL starts the configured native executable directly");
        check(wslCommand.contains("/mnt/c/Users/Ben Briscoe/request.json"), "Drive path converts to WSL");
        check(wslCommand.get(wslCommand.indexOf("--simulation-root") + 1).equals("/mnt/c/Users/Ben Briscoe"),
                "WSL resource roots use the native output directory, independent of the JVM host filesystem");
        check(remoteRuntime.nativePath("\\\\wsl$\\Ubuntu-22.04\\home\\ben\\source.json")
                .equals("/home/ben/source.json"), "Configured WSL UNC path converts");
        check(remoteRuntime.nativePath("/home/ben/source.json").equals("/home/ben/source.json"),
                "An existing native WSL path stays native");
        List<String> catalog = remoteRuntime.catalogCommand(Path.of("C:\\catalog.json"), List.of("Power", "Custom & names"));
        check(catalog.contains("/opt/glue/lib") && catalog.contains("/mnt/c/Users/Ben Briscoe/custom models"),
                "Catalog includes explicit native library directories");
        check(catalog.contains("Custom & names"), "Library names remain unsplit arguments");
        List<String> audit = remoteRuntime.auditCommand(
                Path.of("C:\\catalog.json"), Path.of("C:\\snapshot.json"), Path.of("C:\\audit report.json"));
        check(audit.contains("glue_cameo.audit") && audit.contains("-m"), "Audit invokes the shared Python module");
        check(audit.contains("/mnt/c/Users/Ben Briscoe/Documents/Glue bindings.json"), "Audit preserves manifest path spaces");
        check(audit.contains("/opt/glue/bindings/power.json"), "Audit supports WSL UNC manifests");
        check(audit.contains("2026.11.1"), "Audit pins the expected Core contract version");
        rejected(() -> remoteRuntime.nativePath("\\\\wsl.localhost\\Debian\\home\\ben\\source.json"),
                "A wrong-distribution UNC path must fail");
        rejected(() -> remoteRuntime.nativePath("C:\\Users\\ben\\..\\other.json"), "Parent traversal must fail");
        rejected(() -> remoteRuntime.nativePath("C:\\source\n.json"), "Control characters must fail");
        rejected(() -> remoteRuntime.nativePath("relative.json"), "Implicit relative file paths must fail");
        rejected(() -> remoteRuntime.nativePath("\\\\file-server\\share\\source.json"), "Other UNC paths must fail");
        rejected(() -> new RuntimeLaunch(local(directory)).auditCommand(request, request, report),
                "An audit needs explicit manifest bindings");
    }

    private static void testSettings(Path directory) throws IOException {
        RuntimeSettings settings = local(directory);
        check(settings.get("glueConfig").equals("glue-config"), "Default runtime is the Core configuration command");
        check(settings.lines("manifests").isEmpty() && settings.lines("libraryPaths").isEmpty(),
                "No product bindings or native library directories are assumed");
        List<String> coreCatalog = new RuntimeLaunch(settings).catalogCommand(directory.resolve("core-catalog.json"));
        check(!coreCatalog.contains("--load-library") && !coreCatalog.contains("--library-path"),
                "Core-only catalog inspection does not load extension libraries");
        settings.set("manifests", directory.resolve("first.json") + "\r\n\r\n" + directory.resolve("second.json"));
        settings.set("libraryPaths", directory.resolve("local model library").toString());
        settings.requireManifests();
        check(settings.lines("manifests").size() == 2, "Manifest lists normalize CRLF and ignore empty lines");
        Path file = directory.resolve("settings/cameo-foundation.properties");
        settings.save(file);
        check(RuntimeSettings.load(file).snapshot().equals(settings.snapshot()), "Settings persist without losing paths");
        check(RuntimeSettings.load(directory.resolve("missing.properties")).get("mode").equals("local"),
                "Missing settings produce editable defaults");
        rejected(() -> settings.set("unknown", "anything"), "Unknown settings must not be silently accepted");
        rejected(() -> settings.set("glueConfig", "bad\ncommand"), "Executable setting must not accept newlines");
        settings.set("mode", "ssh");
        rejected(settings::validate, "Only explicit local/WSL operation is supported");
        RuntimeSettings unconfigured = wsl();
        unconfigured.set("distribution", "");
        rejected(unconfigured::validate, "WSL requires a selected distribution");
        unconfigured = local(directory);
        unconfigured.set("glueConfig", "");
        rejected(unconfigured::validate, "A native configuration executable is required");
    }

    private static List<String> childCommand(String mode) {
        String javaExecutable = Path.of(System.getProperty("java.home"), "bin", "java").toString();
        String classpath = java.util.Arrays.stream(System.getProperty("java.class.path")
                .split(java.util.regex.Pattern.quote(File.pathSeparator)))
                .map(path -> Path.of(path).toAbsolutePath().toString())
                .collect(java.util.stream.Collectors.joining(File.pathSeparator));
        return List.of(javaExecutable, "-cp", classpath, RuntimeLaunchTest.class.getName(), mode);
    }

    private static void testProcessBoundary(Path directory) throws Exception {
        RuntimeLaunch launch = new RuntimeLaunch(local(directory));
        Path stdout = directory.resolve("process stdout.txt");
        Path stderr = directory.resolve("process stderr.txt");
        RuntimeLaunch.Result success = launch.run(childCommand("--child-success"), stdout, stderr, 10);
        check(success.successful() && success.exitCode() == 0, "Successful process returns exit status");
        check(Files.readString(stdout).equals("output" + System.lineSeparator()), "Standard output is captured separately");
        check(Files.readString(stderr).equals("diagnostic" + System.lineSeparator()), "Standard error is captured separately");
        RuntimeLaunch.Result failure = launch.run(childCommand("--child-fail"), stdout, stderr, 10);
        check(!failure.successful() && failure.exitCode() == 7, "Failure status is retained for structured CLI errors");
        try {
            launch.run(childCommand("--child-sleep"), stdout, stderr, 1);
            throw new AssertionError("A bounded process must time out");
        } catch (IOException expected) {
            check(expected.getMessage().contains("timed out"), "Timeout is reported clearly");
        }
        rejected(() -> {
            try { launch.run(childCommand("--child-success"), stdout, stdout, 10); }
            catch (IOException | InterruptedException error) { throw new AssertionError(error); }
        }, "Capture destinations must remain separate");
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 1 && args[0].startsWith("--child-")) {
            if (args[0].equals("--child-sleep")) { Thread.sleep(10000); return; }
            System.out.println("output");
            System.err.println("diagnostic");
            if (args[0].equals("--child-fail")) { System.exit(7); }
            return;
        }
        Path temporary = Files.createTempDirectory("glue-runtime-contract-");
        try {
            testPathsAndCommands(temporary);
            testSettings(temporary);
            testProcessBoundary(temporary);
            System.out.println("RuntimeLaunchTest: " + checks + " checks passed");
        } finally {
            try (java.util.stream.Stream<Path> entries = Files.walk(temporary)) {
                entries.sorted(java.util.Comparator.reverseOrder()).forEach(path -> {
                    try { Files.deleteIfExists(path); } catch (IOException error) { throw new RuntimeException(error); }
                });
            }
        }
    }
}
