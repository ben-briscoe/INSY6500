package org.radiance.aostudy;

import java.io.IOException;
import java.io.InputStream;
import java.net.URI;
import java.net.URISyntaxException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Properties;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Pure path/command helpers, separate from the Cameo API and Swing actions. */
final class BridgeLaunch {
    private static void pathParts(String path) {
        if (path.indexOf('\n') >= 0 || path.indexOf('\r') >= 0 || path.indexOf('\0') >= 0
                || Arrays.asList(path.replace('\\', '/').split("/")).contains("..")) {
            throw new IllegalArgumentException("Paths must not contain control characters or parent traversal");
        }
    }

    static String toWslPath(String path, String distribution) {
        pathParts(path);
        String normalized = path.replace('\\', '/');
        Matcher drive = Pattern.compile("^([A-Za-z]):/(.*)$").matcher(normalized);
        if (drive.matches()) {
            return "/mnt/" + drive.group(1).toLowerCase(Locale.ROOT) + "/" + drive.group(2);
        }
        for (String server : List.of("//wsl.localhost/", "//wsl$/")) {
            if (normalized.regionMatches(true, 0, server, 0, server.length())) {
                String rest = normalized.substring(server.length());
                int slash = rest.indexOf('/');
                if (slash <= 0 || !rest.substring(0, slash).equalsIgnoreCase(distribution)) {
                    throw new IllegalArgumentException("The selected file belongs to a different WSL distribution");
                }
                return rest.substring(slash);
            }
        }
        if (normalized.startsWith("/") && !normalized.startsWith("//")) { return normalized; }
        throw new IllegalArgumentException("Choose a local Windows file or a file in the configured WSL distribution");
    }

    static String toWindowsWslPath(String path, String distribution) {
        pathParts(path);
        if (!path.startsWith("/") || path.startsWith("//")) {
            throw new IllegalArgumentException("An absolute WSL path is required");
        }
        return "\\\\wsl.localhost\\" + distribution + path.replace('/', '\\');
    }

    static List<String> command(BridgeSettings settings, String selectedModel) {
        return command(settings, selectedModel, null);
    }

    static List<String> command(BridgeSettings settings, String selectedModel, String selectedStudy) {
        settings.validate();
        List<String> args = new ArrayList<>(List.of(
                "wsl.exe", "--distribution", settings.get("distribution"), "--exec",
                settings.get("campaignCommand"), "launch-console",
                "--profile", settings.get("profile"), "--state-directory", settings.get("stateDirectory"),
                "--session-file", settings.sessionFile(), "--session-properties", settings.sessionProperties()));
        if (selectedModel != null) {
            String model = toWslPath(selectedModel, settings.get("distribution"));
            if (!model.toLowerCase(Locale.ROOT).endsWith(".sysml")) {
                throw new IllegalArgumentException("Select an exported SysML textual notation file (.sysml)");
            }
            args.add("--model"); args.add(model);
            args.add("--study-element"); args.add(settings.requireStudyElement());
        }
        if (selectedStudy != null) {
            String study = toWslPath(selectedStudy, settings.get("distribution"));
            if (!study.toLowerCase(Locale.ROOT).endsWith(".json")) {
                throw new IllegalArgumentException("Select a portable Glue study definition (.json)");
            }
            args.add("--study-definition"); args.add(study);
        }
        return args;
    }

    static URI browserUri(Properties session) throws IOException {
        String base = session.getProperty("url", "");
        String token = session.getProperty("token", "");
        try {
            URI parsed = new URI(base);
            if (!"http".equals(parsed.getScheme()) || !"127.0.0.1".equals(parsed.getHost())
                    || parsed.getPort() < 1 || parsed.getPort() > 65535 || parsed.getUserInfo() != null
                    || parsed.getRawQuery() != null || parsed.getRawFragment() != null
                    || !"/".equals(parsed.getPath()) || !token.matches("[A-Za-z0-9_-]{20,128}")) {
                throw new IOException("The local console did not publish a valid private loopback session");
            }
            return new URI(base + "#" + token);
        } catch (URISyntaxException error) {
            throw new IOException("The local console session URL is invalid");
        }
    }

    static URI readBrowserUri(Path path) throws IOException {
        if (!Files.isRegularFile(path) || Files.size(path) > 65536) {
            throw new IOException("A small local console session record is required");
        }
        Properties session = new Properties();
        try (InputStream stream = Files.newInputStream(path)) { session.load(stream); }
        return browserUri(session);
    }
}
