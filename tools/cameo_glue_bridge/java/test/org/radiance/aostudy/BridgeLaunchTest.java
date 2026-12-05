package org.radiance.aostudy;

import java.io.IOException;
import java.net.URI;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Properties;

/** No Cameo, remote host, browser or GPU is started by these contract checks. */
public final class BridgeLaunchTest {
    private static int checks;
    private static void equal(Object actual, Object expected) {
        checks++;
        if (!java.util.Objects.equals(actual, expected)) { throw new AssertionError(actual + " != " + expected); }
    }
    private static void rejects(Runnable operation) {
        checks++;
        try { operation.run(); } catch (IllegalArgumentException expected) { return; }
        throw new AssertionError("Expected input rejection");
    }
    private static void badUri(String url, String token) throws IOException {
        checks++;
        Properties p = new Properties(); p.setProperty("url", url); p.setProperty("token", token);
        try { BridgeLaunch.browserUri(p); } catch (IOException expected) { return; }
        throw new AssertionError("Expected loopback session rejection");
    }
    public static void main(String[] args) throws Exception {
        String previousLegacyExport = System.getProperty("glue.campaign.legacyTextExport");
        try {
            System.clearProperty("glue.campaign.legacyTextExport");
            equal(BridgeSettings.legacyTextExportEnabled(), false);
            System.setProperty("glue.campaign.legacyTextExport", "true");
            equal(BridgeSettings.legacyTextExportEnabled(), true);
            System.setProperty("glue.campaign.legacyTextExport", "false");
            equal(BridgeSettings.legacyTextExportEnabled(), false);
        } finally {
            if (previousLegacyExport == null) { System.clearProperty("glue.campaign.legacyTextExport"); }
            else { System.setProperty("glue.campaign.legacyTextExport", previousLegacyExport); }
        }
        String distro = "Ubuntu-22.04";
        equal(BridgeLaunch.toWslPath("C:\\Users\\bbriscoe\\Documents\\AO Study\\beam.sysml", distro), "/mnt/c/Users/bbriscoe/Documents/AO Study/beam.sysml");
        equal(BridgeLaunch.toWslPath("\\\\wsl.localhost\\Ubuntu-22.04\\home\\bbriscoe\\beam.sysml", distro), "/home/bbriscoe/beam.sysml");
        equal(BridgeLaunch.toWslPath("\\\\wsl$\\Ubuntu-22.04\\home\\bbriscoe\\beam.sysml", distro), "/home/bbriscoe/beam.sysml");
        rejects(() -> BridgeLaunch.toWslPath("\\\\other-host\\share\\beam.sysml", distro));
        rejects(() -> BridgeLaunch.toWslPath("\\\\wsl.localhost\\OtherDistro\\home\\beam.sysml", distro));
        rejects(() -> BridgeLaunch.toWslPath("C:\\Users\\..\\secret.sysml", distro));
        rejects(() -> BridgeLaunch.toWslPath("relative.sysml", distro));
        rejects(() -> BridgeLaunch.toWslPath("C:\\a\nfile.sysml", distro));
        equal(BridgeLaunch.toWindowsWslPath("/home/bbriscoe/state/session.properties", distro), "\\\\wsl.localhost\\Ubuntu-22.04\\home\\bbriscoe\\state\\session.properties");
        BridgeSettings settings = new BridgeSettings();
        equal(settings.get("campaignCommand").endsWith("/.local/bin/glue-campaign"), true);
        equal(settings.get("profile").endsWith("/.config/glue/campaign-profile.json"), true);
        equal(settings.get("studyElement"), "");
        settings.validate();
        equal(BridgeLaunch.command(settings, null).contains("--study-element"), false);
        rejects(() -> BridgeLaunch.command(settings, "C:\\Study\\system.sysml"));
        equal(settings.snapshot().values().stream().anyMatch(value -> value.contains("/workspace/optics")), false);
        equal(settings.snapshot().values().stream().anyMatch(value -> value.contains("/workspace/models")), false);
        equal(settings.snapshot().values().stream().anyMatch(value -> value.contains("/workspace/adaptive_optics_study")), false);
        settings.set("campaignCommand", "/home/bbriscoe/Glue Tools/bin/glue-campaign");
        settings.set("profile", "/home/bbriscoe/a profile;literal.json");
        settings.set("studyElement", "MechanicsStudy::Studies::'Motor speed sweep'");
        List<String> command = BridgeLaunch.command(settings, "C:\\AO Study\\beam.sysml");
        equal(command.subList(0, 6), List.of("wsl.exe", "--distribution", distro, "--exec",
                "/home/bbriscoe/Glue Tools/bin/glue-campaign", "launch-console"));
        equal(command.stream().anyMatch(value -> value.startsWith("PYTHONPATH=")), false);
        equal(command.contains("/usr/bin/python3"), false);
        equal(command.get(command.indexOf("--profile") + 1), "/home/bbriscoe/a profile;literal.json");
        equal(command.get(command.indexOf("--model") + 1), "/mnt/c/AO Study/beam.sysml");
        equal(command.get(command.indexOf("--study-element") + 1), "MechanicsStudy::Studies::'Motor speed sweep'");
        settings.set("studyElement", "ThermalStudy::Tests::cooling");
        List<String> proof = BridgeLaunch.command(settings, "C:\\AO Study\\beam.sysml");
        equal(proof.get(proof.indexOf("--study-element") + 1), "ThermalStudy::Tests::cooling");
        equal(command.contains("sh"), false);
        equal(BridgeLaunch.command(settings, null).contains("--model"), false);
        settings.set("studyElement", "");
        settings.validate();
        List<String> generic = BridgeLaunch.command(settings, null, "C:\\Study Package\\study.json");
        equal(generic.get(generic.indexOf("--study-definition") + 1), "/mnt/c/Study Package/study.json");
        equal(generic.contains("--model"), false);
        equal(generic.contains("--study-element"), false);
        settings.set("studyElement", "Unqualified");
        rejects(settings::validate);
        settings.set("studyElement", "");
        rejects(() -> BridgeLaunch.command(settings, null, "C:\\Study Package\\worker.exe"));
        rejects(() -> BridgeLaunch.command(settings, "C:\\AO Study\\beam.exe"));
        rejects(() -> settings.set("profile", "a\nb"));
        settings.set("campaignCommand", "relative/glue-campaign");
        rejects(settings::validate);
        settings.set("campaignCommand", "/home/bbriscoe/Glue Tools/bin/glue-campaign");
        Properties session = new Properties();
        session.setProperty("url", "http://127.0.0.1:45678/");
        String token = "abcdefghijklmnopqrstuvwxyz_123456789";
        session.setProperty("token", token);
        equal(BridgeLaunch.browserUri(session), new URI("http://127.0.0.1:45678/#" + token));
        badUri("http://remote.example:45678/", token);
        badUri("http://127.0.0.1:45678/?token=bad", token);
        badUri("http://127.0.0.1:45678/#bad", token);
        badUri("file:///tmp/example", token);
        badUri("http://127.0.0.1:45678/", "bad token");
        Path temporary = Files.createTempDirectory("glue-campaign-plugin-test-");
        try {
            Path file = temporary.resolve("settings.properties");
            settings.save(file);
            equal(BridgeSettings.load(file).snapshot(), settings.snapshot());

            Path legacyFile = temporary.resolve("legacy.properties");
            Properties legacy = new Properties();
            legacy.setProperty("distribution", "ReviewedDistro");
            legacy.setProperty("campaignCommand", "/old/adaptive_optics_study/bin/glue-campaign");
            legacy.setProperty("profile", "/private/existing-profile.json");
            legacy.setProperty("stateDirectory", "/private/existing-state");
            legacy.setProperty("studyElement", "Existing::Study");
            legacy.setProperty("python", "/old/system/python3");
            legacy.setProperty("bridgeRoot", "/old/adaptive_optics_study/tools");
            legacy.setProperty("unrelatedPreference", "retain-me");
            try (var stream = Files.newOutputStream(legacyFile)) { legacy.store(stream, "Existing settings"); }
            BridgeSettings migrated = BridgeSettings.load(legacyFile);
            for (String key : List.of("distribution", "campaignCommand", "profile", "stateDirectory", "studyElement",
                    "python", "bridgeRoot", "unrelatedPreference")) {
                equal(migrated.get(key), legacy.getProperty(key));
            }
            List<String> migratedCommand = BridgeLaunch.command(migrated, null);
            equal(migratedCommand.get(2), "ReviewedDistro");
            equal(migratedCommand.get(4), "/old/adaptive_optics_study/bin/glue-campaign");
            equal(migratedCommand.contains("/old/system/python3"), false);
            equal(migratedCommand.contains("/old/adaptive_optics_study/tools"), false);
            migrated.save(legacyFile);
            equal(BridgeSettings.load(legacyFile).get("unrelatedPreference"), "retain-me");
            equal(BridgeSettings.load(legacyFile).get("python"), "/old/system/python3");
        } finally {
            try (var paths = Files.walk(temporary)) {
                for (Path path : paths.sorted(java.util.Comparator.reverseOrder()).toList()) { Files.deleteIfExists(path); }
            }
        }
        System.out.println("Passed " + checks + " pure Java plugin path/launch/session checks; no Cameo or cluster started.");
    }
}
