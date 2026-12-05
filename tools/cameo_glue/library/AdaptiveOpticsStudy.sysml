package AdaptiveOpticsStudy {
    doc /* Catalog alignment candidate importing GlueCore; live import and native layout export are unverified. Existing optical layout/view bodies are retained for reviewed execution-instance population. User-approved optical architecture linked to versioned native Glue layout packages. This model describes component composition; optical numerical qualification is recorded separately from tooling integration. Beams are independent optical channels sharing the explicitly referenced physical media and mirror surfaces; launch/return isolation is assumed ideal. */
    private import GlueCore::*;
    private import glueoptics::OpticsApi::*;
    private import glueoptics::Optics::*;
    private import ScalarValues::*;
    package 'API Contracts' {
        doc /* Opaque native publication values, display-only ports and abstract raw API interfaces. Raw API definitions are separate from native implementation facades. Raw APIs and abstract implementation bases are descriptive Cameo definitions; they require no native API registration and are never constructed as native models. */
        private import ScalarValues::*;
        private import glueoptics::OpticsApi::*;
        doc /* Reference and method names below come from the native header/registration inventory. Raw Api::Optics interfaces and implementation facades have separate bindings; API definitions do not introduce additional physical components. Framework lifecycle/registration methods and private buffers are intentionally omitted. API functions are non-executable signatures; viewing this model does not run the optical physics. Display ports visualize the associated native publications/references and do not introduce extra Glue resources. */
        port def BeamBundlePort {
            out item fields : OpticalField [*] ordered;
        }
        port def CommandBundlePort {
            out item commands : MirrorCommandFrame [*] ordered;
        }
        interface def ScalarFieldLink {
            end sending : FieldPort;
            end receiving : ~FieldPort;
            flow sending.value to receiving.value;
        }
        interface def BeamBundleLink {
            end sending : BeamBundlePort;
            end receiving : ~BeamBundlePort;
            flow sending.fields to receiving.fields;
        }
        interface def CommandBundleLink {
            end sending : CommandBundlePort;
            end receiving : ~CommandBundlePort;
            flow sending.commands to receiving.commands;
        }
    }
    package 'Simulation Assets' {
        doc /* Versioned package manifests, XML templates and per-unit calibration/reference files. These configuration-level resources are resolved by the generic layout-package worker. They are not optical physics objects. Missing required resources prohibit execution. Native input mappings and target model references are explicit, while exact file payload hashes are pinned together by a later campaign lock. */
        private import ScalarValues::*;
        private import AdaptiveOpticsStudy::'API Contracts'::*;
        part def ArtifactResource {
            doc /* Versioned package resource, not an optical simulation model. URIs are relative to the exported simulation package root. Unresolved payloads/templates are not execution-ready; a campaign lock records exact resolved hashes together with the SysML snapshot, avoiding circular self-hashes. */
            attribute uri : String;
            attribute sha256 : String;
            attribute version : String;
            attribute status : String;
        }
        part def GlueXmlTemplate :> ArtifactResource {
            attribute layoutIdentifier : String;
        }
        part def LayoutManifest :> ArtifactResource {
            attribute layoutIdentifier : String;
            attribute schemaVersion : String;
            ref part xmlTemplate : GlueXmlTemplate;
            ref part calibrationFiles : CalibrationResource [*] ordered;
            ref part nominalFields : NominalFieldResource [*] ordered;
        }
        part def CalibrationResource :> ArtifactResource {
            doc /* Versioned configuration resource. The generic package worker resolves this file and binds its declared fields into registered native inputs before Glue execution. Uploaded once and pinned in the per-run record. Per-unit calibration applicability remains explicit; a valid package is not a claim of laboratory calibration. */
            attribute unitIdentifier : String;
            attribute calibrationIdentifier : String;
            attribute validOpticalConfiguration : String;
            ref part targetModel;
            attribute nativeInputNames : String [*] ordered;
            port calibrationOut : CalibrationPort;
        }
        part def WfsCalibrationResource :> CalibrationResource;
        part def DetectorCalibrationResource :> CalibrationResource;
        part def ReconstructorCalibrationResource :> CalibrationResource;
        part def ControlCalibrationResource :> CalibrationResource;
        part def NominalFieldResource :> CalibrationResource {
            attribute referencePlane : String;
        }
        part def StudyDefinitionFile :> ArtifactResource {
            doc /* Portable glue-study-v1 JSON definition linked to the physical layout instances. The bridge reads its declared parameters, ranges, sampling method and stable seeds, materializes matched cases and submits them to the native worker. This resource is not a Cameo-native sampler or a physical simulation model. The campaign lock pins the exact model export, study and all layout assets together. */
            attribute schemaVersion : String;
            attribute samplingBackend : String;
            ref part layouts : LayoutManifest [1..*] ordered;
        }
    }
    package 'Layout Assemblies' {
        doc /* Generic configuration composition, not new physical simulation classes. TurbulenceRegion groups arbitrary native layers; OpticalBench groups a complete optical setup and its resource manifest. */
        private import ScalarValues::*;
        private import AdaptiveOpticsStudy::'API Contracts'::*;
        private import glueoptics::Optics::*;
        private import AdaptiveOpticsStudy::'Simulation Assets'::*;
        part def TurbulenceRegion {
            doc /* Generic configuration assembly of physical layers, not a pre-existing single native model. Its VonKarmanPhaseScreen instances represent one shared region. Every beam pass references the same realizations through its own PhaseScreenView objects. Layer count is not tied to sensor or DM count. A native Glue system/container may group these models without adding new turbulence physics. */
            attribute regionIdentifier : String;
            attribute length_m : Real;
            attribute layerCount : Integer;
            attribute layerPositions_m : Real [1..*] ordered;
            ref part fftSolver : FftSolver;
            part layers : VonKarmanPhaseScreen [1..*] ordered;
            private import SequenceFunctions::size;
            private import ControlFunctions::forAll;
            assert constraint {
                size(layers) == layerCount and size(layerPositions_m) == layerCount
            }
            assert constraint {
                (1..size(layers))->forAll {
                    in i;
                    layers#(i).fftSolver === fftSolver
                }
            }
            assert constraint {
                (1..size(layerPositions_m))->forAll {
                    in i;
                    layerPositions_m#(i) > 0 and layerPositions_m#(i) < length_m and (i == 1 or layerPositions_m#(i) > layerPositions_m#(i - 1))
                }
            }
        }
        part def OpticalBench {
            attribute correctionMode : String;
            attribute idealChannelIsolation : Boolean;
            attribute geometryStatus : String;
            attribute scenarioContract : String;
            ref part layoutManifest : LayoutManifest;
            ref part xmlTemplate : GlueXmlTemplate;
            ref part studyDefinition : StudyDefinitionFile;
        }
        part def ConfigurationAssembly {
            doc /* Generic configuration container, not a native physics model. Child components and typed boundary-port delegations are owned by each concrete usage. No fixed count of sources, layers, mirrors or sensing stations is imposed. */
        }
        part def CorrectionOptics :> ConfigurationAssembly;
        part def TurbulenceEnvironment :> ConfigurationAssembly;
        part def BeaconOptics :> ConfigurationAssembly;
        part def WavefrontSensingAndControl :> ConfigurationAssembly;
        part def EvaluationAssembly :> ConfigurationAssembly;
        part def OpticalTrainAssembly :> ConfigurationAssembly;
        part def WfsStationAssembly :> ConfigurationAssembly;
        part def SimulationSupport :> ConfigurationAssembly;
        part def SimulationAssetCollection :> ConfigurationAssembly;
    }
    package 'Optics Layouts' {
        doc /* Three separately configured optical layouts. The same source specification, environmental scenario/seed identities, exit aperture and scoring definition are intended across comparisons; each layout retains its own required passive optics and clear-path reference. Each layout points to its native XML template and per-unit assets through its package manifest. Missing or unqualified calibration resources are reported explicitly rather than replaced with another layout calibration. */
        private import AdaptiveOpticsStudy::'API Contracts'::*;
        private import glueoptics::Optics::*;
        private import AdaptiveOpticsStudy::'Simulation Assets'::*;
        private import AdaptiveOpticsStudy::'Layout Assemblies'::*;
        private import ScalarValues::*;
        private import SequenceFunctions::size;
        private import ControlFunctions::forAll;
        part 'MCAO Testbed' : OpticalBench {
            doc /* Beam-path configuration: original leaf identities, native values, optical ordering, control and sharing are preserved. Eight typed summary interfaces collect exact existing scalar optical/command publications; independent beam fields are not mixed. Detailed connections remain below the overview. Numerical geometry/calibration remains unqualified. */
            :>> correctionMode = "MCAO";
            :>> idealChannelIsolation = true;
            :>> geometryStatus = "Approved component architecture; calibration and numerical qualification tracked separately";
            :>> scenarioContract = "Environmental scenario and realization seeds are shared across layouts independently of layout, view, template, and calibration identity";
            part 'Primary Source' : GaussianLaserSource {
                :>> wavelength = 1070;
            }
            part 'Primary Scoring' : NativeFieldMetrics;
            part 'Corrective Optics' : CorrectionOptics {
                port 'Primary beam to correction in' : ~FieldPort {
                    doc /* primary_optical_in; delegates existing Primary beam to correction; no new optical computation. */
                }
                port 'Primary beam to turbulence out' : FieldPort {
                    doc /* primary_optical_out; delegates existing Primary beam to turbulence; no new optical computation. */
                }
                port 'NF return to correction in' : ~FieldPort {
                    doc /* nf_optical_in; delegates existing NF return to correction; no new optical computation. */
                }
                port 'Corrected NF return out' : FieldPort {
                    doc /* nf_optical_out; delegates existing Corrected NF return; no new optical computation. */
                }
                port 'NF return to sensing out' : FieldPort {
                    doc /* nf_optical_out; delegates existing NF return to sensing; no new optical computation. */
                }
                port 'NF DM commands in' : ~CommandPort {
                    doc /* shared_command_in; delegates existing NF DM commands; no new optical computation. */
                }
                port 'FF return to correction in' : ~FieldPort {
                    doc /* ff_optical_in; delegates existing FF return to correction; no new optical computation. */
                }
                port 'Corrected FF return out' : FieldPort {
                    doc /* ff_optical_out; delegates existing Corrected FF return; no new optical computation. */
                }
                port 'FF return to sensing out' : FieldPort {
                    doc /* ff_optical_out; delegates existing FF return to sensing; no new optical computation. */
                }
                port 'FF DM commands in' : ~CommandPort {
                    doc /* shared_command_in; delegates existing FF DM commands; no new optical computation. */
                }
                port 'Primary beam in' : ~FieldPort {
                    in item :>> value = 'Primary Correction Train'.'Primary Source Conditioner'.fieldIn.value;
                }
                port 'Primary beam out' : FieldPort {
                    out item :>> value = 'Primary Correction Train'.'Primary Launch Lens'.fieldOut.value;
                }
                port 'Affected beacons in' : ~BeamBundlePort {
                    in item :>> fields = ('NF Return Correction Train'.'NF Return Launch Lens'.fieldIn.value,
                                          'FF Return Correction Train'.'FF Return Launch Lens'.fieldIn.value);
                }
                port 'Corrected beacons to sensing' : BeamBundlePort {
                    out item :>> fields = ('NF Return Correction Train'.'NF WFS Port'.fieldOut.value, 'FF Return Correction Train'.'FF WFS Port'.fieldOut.value);
                }
                port 'Corrected beacons to scoring' : BeamBundlePort {
                    out item :>> fields = ('NF Return Correction Train'.'NF Score Port'.fieldOut.value, 'FF Return Correction Train'.'FF Score Port'.fieldOut.value);
                }
                port 'Mirror commands in' : ~CommandBundlePort {
                    in item :>> commands = ('NF DM Unit'.commandsIn.value, 'FF DM Unit'.commandsIn.value);
                }
                part 'Primary Correction Train' : OpticalTrainAssembly {
                    port 'Primary beam to correction in' : ~FieldPort {
                        doc /* primary_optical_in; delegates existing Primary beam to correction; no new optical computation. */
                    }
                    port 'FF DM Unit surface in' : ~SurfacePort {
                        doc /* primary_reference_in; delegates existing FF DM Unit surface; no new optical computation. */
                    }
                    port 'NF DM Unit surface in' : ~SurfacePort {
                        doc /* primary_reference_in; delegates existing NF DM Unit surface; no new optical computation. */
                    }
                    port 'Primary beam to turbulence out' : FieldPort {
                        doc /* primary_optical_out; delegates existing Primary beam to turbulence; no new optical computation. */
                    }
                    part 'Primary Source Conditioner' : ThinLens;
                    part 'Primary Pass through FF DM' : DeformableMirror;
                    part 'Primary Relay Input' : FresnelFFTPropagation;
                    part 'Primary Conjugate Relay Lens' : ThinLens;
                    part 'Primary Relay Output' : FresnelFFTPropagation;
                    part 'Primary Pass through NF DM' : DeformableMirror;
                    part 'Primary Propagation to Launch Lens' : FresnelFFTPropagation {
                        doc /* Finite separation from the primary aperture mirror to the launch lens; native PrimaryToLaunch. The earlier review omitted this propagation model. */
                        :>> dz = 0.1;
                    }
                    part 'Primary Launch Lens' : ThinLens;
                    connection 'Primary beam to correction' connect 'Primary beam to correction in' to 'Primary Source Conditioner'.fieldIn;
                    connection 'Primary beam to correction 2' connect 'Primary Source Conditioner'.fieldOut to 'Primary Pass through FF DM'.fieldIn;
                    connection 'FF DM Unit surface' connect 'FF DM Unit surface in' to 'Primary Pass through FF DM'.surfaceIn;
                    connection 'Primary beam to correction 3' connect 'Primary Pass through FF DM'.fieldOut to 'Primary Relay Input'.fieldIn;
                    connection 'Primary beam to correction 4' connect 'Primary Relay Input'.fieldOut to 'Primary Conjugate Relay Lens'.fieldIn;
                    connection 'Primary beam to correction 5' connect 'Primary Conjugate Relay Lens'.fieldOut to 'Primary Relay Output'.fieldIn;
                    connection 'Primary beam to correction 6' connect 'Primary Relay Output'.fieldOut to 'Primary Pass through NF DM'.fieldIn;
                    connection 'NF DM Unit surface' connect 'NF DM Unit surface in' to 'Primary Pass through NF DM'.surfaceIn;
                    connection 'Primary beam to correction 7' connect 'Primary Pass through NF DM'.fieldOut to 'Primary Propagation to Launch Lens'.fieldIn;
                    connection 'Primary beam to launch lens' connect 'Primary Propagation to Launch Lens'.fieldOut to 'Primary Launch Lens'.fieldIn;
                    connection 'Primary beam to turbulence' connect 'Primary Launch Lens'.fieldOut to 'Primary beam to turbulence out';
                }
                part 'NF Return Correction Train' : OpticalTrainAssembly {
                    port 'NF return to correction in' : ~FieldPort {
                        doc /* nf_optical_in; delegates existing NF return to correction; no new optical computation. */
                    }
                    port 'NF DM Unit surface in' : ~SurfacePort {
                        doc /* nf_reference_in; delegates existing NF DM Unit surface; no new optical computation. */
                    }
                    port 'Corrected NF return out' : FieldPort {
                        doc /* nf_optical_out; delegates existing Corrected NF return; no new optical computation. */
                    }
                    port 'NF return to sensing out' : FieldPort {
                        doc /* nf_optical_out; delegates existing NF return to sensing; no new optical computation. */
                    }
                    part 'NF Return Launch Lens' : ThinLens;
                    part 'NF Return to Aperture DM' : FresnelFFTPropagation;
                    part 'NF Return Pass through NF DM' : DeformableMirror;
                    part 'NF WFS Relay Input' : FresnelFFTPropagation;
                    part 'NF WFS Relay Lens A' : ThinLens;
                    part 'NF WFS Relay Middle' : FresnelFFTPropagation;
                    part 'NF WFS Relay Lens B' : ThinLens;
                    part 'NF WFS Relay Output' : FresnelFFTPropagation;
                    part 'NF WFS Pupil Collimator' : ThinLens;
                    part 'NF Receiver Splitter' : BeamSplitter {
                        :>> transmission = 0.8;
                        :>> reflection = 0.2;
                    }
                    part 'NF WFS Port' : BeamSplitterOutput {
                        :>> 'port' = "reflected";
                        :>> planeName = "NF WFS Pupil";
                    }
                    part 'NF Score Port' : BeamSplitterOutput {
                        :>> 'port' = "transmitted";
                        :>> planeName = "NF Beacon Score Plane";
                    }
                    connection 'NF return to correction' connect 'NF return to correction in' to 'NF Return Launch Lens'.fieldIn;
                    connection 'NF return to correction 2' connect 'NF Return Launch Lens'.fieldOut to 'NF Return to Aperture DM'.fieldIn;
                    connection 'NF return to correction 3' connect 'NF Return to Aperture DM'.fieldOut to 'NF Return Pass through NF DM'.fieldIn;
                    connection 'NF DM Unit surface' connect 'NF DM Unit surface in' to 'NF Return Pass through NF DM'.surfaceIn;
                    connection 'NF return to correction 4' connect 'NF Return Pass through NF DM'.fieldOut to 'NF WFS Relay Input'.fieldIn;
                    connection 'NF return to correction 5' connect 'NF WFS Relay Input'.fieldOut to 'NF WFS Relay Lens A'.fieldIn;
                    connection 'NF return to correction 6' connect 'NF WFS Relay Lens A'.fieldOut to 'NF WFS Relay Middle'.fieldIn;
                    connection 'NF return to correction 7' connect 'NF WFS Relay Middle'.fieldOut to 'NF WFS Relay Lens B'.fieldIn;
                    connection 'NF return to correction 8' connect 'NF WFS Relay Lens B'.fieldOut to 'NF WFS Relay Output'.fieldIn;
                    connection 'NF return to correction 9' connect 'NF WFS Relay Output'.fieldOut to 'NF WFS Pupil Collimator'.fieldIn;
                    connection 'NF return to correction 10' connect 'NF WFS Pupil Collimator'.fieldOut to 'NF Receiver Splitter'.fieldIn;
                    connection 'NF return to correction 11' connect 'NF Receiver Splitter'.reflectedFieldOut to 'NF WFS Port'.splitterFieldIn;
                    connection 'NF return to correction 12' connect 'NF Receiver Splitter'.transmittedFieldOut to 'NF Score Port'.splitterFieldIn;
                    connection 'Corrected NF return' connect 'NF Score Port'.fieldOut to 'Corrected NF return out';
                    connection 'NF return to sensing' connect 'NF WFS Port'.fieldOut to 'NF return to sensing out';
                }
                part 'FF Return Correction Train' : OpticalTrainAssembly {
                    port 'FF return to correction in' : ~FieldPort {
                        doc /* ff_optical_in; delegates existing FF return to correction; no new optical computation. */
                    }
                    port 'NF DM Unit surface in' : ~SurfacePort {
                        doc /* ff_reference_in; delegates existing NF DM Unit surface; no new optical computation. */
                    }
                    port 'FF DM Unit surface in' : ~SurfacePort {
                        doc /* ff_reference_in; delegates existing FF DM Unit surface; no new optical computation. */
                    }
                    port 'Corrected FF return out' : FieldPort {
                        doc /* ff_optical_out; delegates existing Corrected FF return; no new optical computation. */
                    }
                    port 'FF return to sensing out' : FieldPort {
                        doc /* ff_optical_out; delegates existing FF return to sensing; no new optical computation. */
                    }
                    part 'FF Return Launch Lens' : ThinLens;
                    part 'FF Return to Aperture DM' : FresnelFFTPropagation;
                    part 'FF Return Pass through NF DM' : DeformableMirror;
                    part 'FF Return Relay Input' : FresnelFFTPropagation;
                    part 'FF Return Conjugate Relay Lens' : ThinLens;
                    part 'FF Return Relay Output' : FresnelFFTPropagation;
                    part 'FF Return Pass through FF DM' : DeformableMirror;
                    part 'FF WFS Relay Input' : FresnelFFTPropagation;
                    part 'FF WFS Relay Lens A' : ThinLens;
                    part 'FF WFS Relay Middle' : FresnelFFTPropagation;
                    part 'FF WFS Relay Lens B' : ThinLens;
                    part 'FF WFS Relay Output' : FresnelFFTPropagation;
                    part 'FF WFS Pupil Collimator' : ThinLens;
                    part 'FF Receiver Splitter' : BeamSplitter {
                        :>> transmission = 0.8;
                        :>> reflection = 0.2;
                    }
                    part 'FF WFS Port' : BeamSplitterOutput {
                        :>> 'port' = "reflected";
                        :>> planeName = "FF WFS Pupil";
                    }
                    part 'FF Score Port' : BeamSplitterOutput {
                        :>> 'port' = "transmitted";
                        :>> planeName = "FF Beacon Score Plane";
                    }
                    connection 'FF return to correction' connect 'FF return to correction in' to 'FF Return Launch Lens'.fieldIn;
                    connection 'FF return to correction 2' connect 'FF Return Launch Lens'.fieldOut to 'FF Return to Aperture DM'.fieldIn;
                    connection 'FF return to correction 3' connect 'FF Return to Aperture DM'.fieldOut to 'FF Return Pass through NF DM'.fieldIn;
                    connection 'NF DM Unit surface' connect 'NF DM Unit surface in' to 'FF Return Pass through NF DM'.surfaceIn;
                    connection 'FF return to correction 4' connect 'FF Return Pass through NF DM'.fieldOut to 'FF Return Relay Input'.fieldIn;
                    connection 'FF return to correction 5' connect 'FF Return Relay Input'.fieldOut to 'FF Return Conjugate Relay Lens'.fieldIn;
                    connection 'FF return to correction 6' connect 'FF Return Conjugate Relay Lens'.fieldOut to 'FF Return Relay Output'.fieldIn;
                    connection 'FF return to correction 7' connect 'FF Return Relay Output'.fieldOut to 'FF Return Pass through FF DM'.fieldIn;
                    connection 'FF DM Unit surface' connect 'FF DM Unit surface in' to 'FF Return Pass through FF DM'.surfaceIn;
                    connection 'FF return to correction 8' connect 'FF Return Pass through FF DM'.fieldOut to 'FF WFS Relay Input'.fieldIn;
                    connection 'FF return to correction 9' connect 'FF WFS Relay Input'.fieldOut to 'FF WFS Relay Lens A'.fieldIn;
                    connection 'FF return to correction 10' connect 'FF WFS Relay Lens A'.fieldOut to 'FF WFS Relay Middle'.fieldIn;
                    connection 'FF return to correction 11' connect 'FF WFS Relay Middle'.fieldOut to 'FF WFS Relay Lens B'.fieldIn;
                    connection 'FF return to correction 12' connect 'FF WFS Relay Lens B'.fieldOut to 'FF WFS Relay Output'.fieldIn;
                    connection 'FF return to correction 13' connect 'FF WFS Relay Output'.fieldOut to 'FF WFS Pupil Collimator'.fieldIn;
                    connection 'FF return to correction 14' connect 'FF WFS Pupil Collimator'.fieldOut to 'FF Receiver Splitter'.fieldIn;
                    connection 'FF return to correction 15' connect 'FF Receiver Splitter'.reflectedFieldOut to 'FF WFS Port'.splitterFieldIn;
                    connection 'FF return to correction 16' connect 'FF Receiver Splitter'.transmittedFieldOut to 'FF Score Port'.splitterFieldIn;
                    connection 'Corrected FF return' connect 'FF Score Port'.fieldOut to 'Corrected FF return out';
                    connection 'FF return to sensing' connect 'FF WFS Port'.fieldOut to 'FF return to sensing out';
                }
                part 'NF DM Unit' : FirstOrderMirrorSurface {
                    :>> mirror = "NF DM Unit";
                }
                part 'FF DM Unit' : FirstOrderMirrorSurface {
                    :>> mirror = "FF DM Unit";
                }
                connection 'Primary beam to correction' connect 'Primary beam to correction in' to 'Primary Correction Train'.'Primary beam to correction in';
                connection 'FF DM Unit surface' connect 'FF DM Unit'.surfaceOut to 'Primary Correction Train'.'FF DM Unit surface in';
                connection 'NF DM Unit surface' connect 'NF DM Unit'.surfaceOut to 'Primary Correction Train'.'NF DM Unit surface in';
                connection 'Primary beam to turbulence' connect 'Primary Correction Train'.'Primary beam to turbulence out' to 'Primary beam to turbulence out';
                connection 'NF return to correction' connect 'NF return to correction in' to 'NF Return Correction Train'.'NF return to correction in';
                connection 'NF DM Unit surface 2' connect 'NF DM Unit'.surfaceOut to 'NF Return Correction Train'.'NF DM Unit surface in';
                connection 'Corrected NF return' connect 'NF Return Correction Train'.'Corrected NF return out' to 'Corrected NF return out';
                connection 'NF return to sensing' connect 'NF Return Correction Train'.'NF return to sensing out' to 'NF return to sensing out';
                connection 'NF DM commands' connect 'NF DM commands in' to 'NF DM Unit'.commandsIn;
                connection 'FF return to correction' connect 'FF return to correction in' to 'FF Return Correction Train'.'FF return to correction in';
                connection 'NF DM Unit surface 3' connect 'NF DM Unit'.surfaceOut to 'FF Return Correction Train'.'NF DM Unit surface in';
                connection 'FF DM Unit surface 2' connect 'FF DM Unit'.surfaceOut to 'FF Return Correction Train'.'FF DM Unit surface in';
                connection 'Corrected FF return' connect 'FF Return Correction Train'.'Corrected FF return out' to 'Corrected FF return out';
                connection 'FF return to sensing' connect 'FF Return Correction Train'.'FF return to sensing out' to 'FF return to sensing out';
                connection 'FF DM commands' connect 'FF DM commands in' to 'FF DM Unit'.commandsIn;
            }
            part Turbulence : TurbulenceEnvironment {
                port 'Primary beam to turbulence in' : ~FieldPort {
                    doc /* primary_optical_in; delegates existing Primary beam to turbulence; no new optical computation. */
                }
                port 'Primary beam return from turbulence out' : FieldPort {
                    doc /* primary_optical_out; delegates existing Primary beam return from turbulence; no new optical computation. */
                }
                port 'NF beacon to turbulence in' : ~FieldPort {
                    doc /* nf_optical_in; delegates existing NF beacon to turbulence; no new optical computation. */
                }
                port 'NF return to correction out' : FieldPort {
                    doc /* nf_optical_out; delegates existing NF return to correction; no new optical computation. */
                }
                port 'FF beacon to turbulence in' : ~FieldPort {
                    doc /* ff_optical_in; delegates existing FF beacon to turbulence; no new optical computation. */
                }
                port 'FF return to correction out' : FieldPort {
                    doc /* ff_optical_out; delegates existing FF return to correction; no new optical computation. */
                }
                port 'Primary beam in' : ~FieldPort {
                    in item :>> value = 'Primary NF Turbulence Pass'.fieldIn.value;
                }
                port 'Primary beam out' : FieldPort {
                    out item :>> value = 'Primary FF Turbulence Pass'.fieldOut.value;
                }
                port 'Beacon beams in' : ~BeamBundlePort {
                    in item :>> fields = ('NF Beacon NF Turbulence Pass'.fieldIn.value, 'FF Beacon FF Turbulence Pass'.fieldIn.value);
                }
                port 'Affected beacons out' : BeamBundlePort {
                    out item :>> fields = ('NF Beacon NF Turbulence Pass'.fieldOut.value, 'FF Beacon NF Turbulence Pass'.fieldOut.value);
                }
                part 'NF Turbulence' : TurbulenceRegion {
                    :>> regionIdentifier = "NF";
                }
                part 'FF Turbulence' : TurbulenceRegion {
                    :>> regionIdentifier = "FF";
                }
                part 'Primary NF Turbulence Pass' : FresnelFFTPropagation;
                part 'Primary NF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                part 'Primary FF Turbulence Pass' : FresnelFFTPropagation {
                    :>> planeName = "Primary Beam Score Plane";
                }
                part 'Primary FF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                part 'NF Beacon NF Turbulence Pass' : FresnelFFTPropagation;
                part 'NF Beacon NF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                part 'FF Beacon FF Turbulence Pass' : FresnelFFTPropagation;
                part 'FF Beacon FF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                part 'FF Beacon NF Turbulence Pass' : FresnelFFTPropagation;
                part 'FF Beacon NF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                connection 'Primary beam to turbulence' connect 'Primary beam to turbulence in' to 'Primary NF Turbulence Pass'.fieldIn;
                connection 'Primary beam to turbulence 2' connect 'Primary NF Turbulence Pass'.fieldOut to 'Primary FF Turbulence Pass'.fieldIn;
                connection 'Primary beam return from turbulence' connect 'Primary FF Turbulence Pass'.fieldOut to 'Primary beam return from turbulence out';
                connection 'NF beacon to turbulence' connect 'NF beacon to turbulence in' to 'NF Beacon NF Turbulence Pass'.fieldIn;
                connection 'NF return to correction' connect 'NF Beacon NF Turbulence Pass'.fieldOut to 'NF return to correction out';
                connection 'FF beacon to turbulence' connect 'FF beacon to turbulence in' to 'FF Beacon FF Turbulence Pass'.fieldIn;
                connection 'FF beacon to turbulence 2' connect 'FF Beacon FF Turbulence Pass'.fieldOut to 'FF Beacon NF Turbulence Pass'.fieldIn;
                connection 'FF return to correction' connect 'FF Beacon NF Turbulence Pass'.fieldOut to 'FF return to correction out';
            }
            part 'Beacon Sources' : BeaconOptics {
                port 'NF beacon to turbulence out' : FieldPort {
                    doc /* nf_optical_out; delegates existing NF beacon to turbulence; no new optical computation. */
                }
                port 'FF beacon to turbulence out' : FieldPort {
                    doc /* ff_optical_out; delegates existing FF beacon to turbulence; no new optical computation. */
                }
                port 'Beacon beams out' : BeamBundlePort {
                    out item :>> fields = ('NF BIL'.fieldOut.value, 'FF BIL'.fieldOut.value);
                }
                part 'NF BIL' : GaussianLaserSource {
                    :>> wavelength = 1070;
                }
                part 'FF BIL' : GaussianLaserSource {
                    :>> wavelength = 1070;
                }
                connection 'NF beacon to turbulence' connect 'NF BIL'.fieldOut to 'NF beacon to turbulence out';
                connection 'FF beacon to turbulence' connect 'FF BIL'.fieldOut to 'FF beacon to turbulence out';
            }
            part 'Wavefront Sensing and Control' : WavefrontSensingAndControl {
                port 'NF return to sensing in' : ~FieldPort {
                    doc /* nf_optical_in; delegates existing NF return to sensing; no new optical computation. */
                }
                port 'NF Detector Calibration in' : ~CalibrationPort {
                    doc /* nf_calibration_in; delegates existing NF Detector Calibration; no new optical computation. */
                }
                port 'NF WFS Calibration in' : ~CalibrationPort {
                    doc /* nf_calibration_in; delegates existing NF WFS Calibration; no new optical computation. */
                }
                port 'NF Reconstructor Calibration in' : ~CalibrationPort {
                    doc /* nf_calibration_in; delegates existing NF Reconstructor Calibration; no new optical computation. */
                }
                port 'NF DM Response Calibration in' : ~CalibrationPort {
                    doc /* nf_calibration_in; delegates existing NF DM Response Calibration; no new optical computation. */
                }
                port 'NF DM commands out' : CommandPort {
                    doc /* nf_command_out; delegates existing NF DM commands; no new optical computation. */
                }
                port 'FF return to sensing in' : ~FieldPort {
                    doc /* ff_optical_in; delegates existing FF return to sensing; no new optical computation. */
                }
                port 'FF Detector Calibration in' : ~CalibrationPort {
                    doc /* ff_calibration_in; delegates existing FF Detector Calibration; no new optical computation. */
                }
                port 'FF WFS Calibration in' : ~CalibrationPort {
                    doc /* ff_calibration_in; delegates existing FF WFS Calibration; no new optical computation. */
                }
                port 'FF Reconstructor Calibration in' : ~CalibrationPort {
                    doc /* ff_calibration_in; delegates existing FF Reconstructor Calibration; no new optical computation. */
                }
                port 'FF DM Response Calibration in' : ~CalibrationPort {
                    doc /* ff_calibration_in; delegates existing FF DM Response Calibration; no new optical computation. */
                }
                port 'FF DM commands out' : CommandPort {
                    doc /* ff_command_out; delegates existing FF DM commands; no new optical computation. */
                }
                port 'Corrected beacons in' : ~BeamBundlePort {
                    in item :>> fields = ('NF Sensing Station'.'NF Lenslet Array'.fieldIn.value, 'FF Sensing Station'.'FF Lenslet Array'.fieldIn.value);
                }
                port 'Mirror commands out' : CommandBundlePort {
                    out item :>> commands = ('NF Sensing Station'.'NF Controller'.commandsOut.value, 'FF Sensing Station'.'FF Controller'.commandsOut.value);
                }
                part 'NF Sensing Station' : WfsStationAssembly {
                    port 'NF return to sensing in' : ~FieldPort {
                        doc /* nf_optical_in; delegates existing NF return to sensing; no new optical computation. */
                    }
                    port 'NF Detector Calibration in' : ~CalibrationPort {
                        doc /* nf_calibration_in; delegates existing NF Detector Calibration; no new optical computation. */
                    }
                    port 'NF WFS Calibration in' : ~CalibrationPort {
                        doc /* nf_calibration_in; delegates existing NF WFS Calibration; no new optical computation. */
                    }
                    port 'NF Reconstructor Calibration in' : ~CalibrationPort {
                        doc /* nf_calibration_in; delegates existing NF Reconstructor Calibration; no new optical computation. */
                    }
                    port 'NF DM Response Calibration in' : ~CalibrationPort {
                        doc /* nf_calibration_in; delegates existing NF DM Response Calibration; no new optical computation. */
                    }
                    port 'NF DM commands out' : CommandPort {
                        doc /* nf_command_out; delegates existing NF DM commands; no new optical computation. */
                    }
                    part 'NF Lenslet Geometry' : LensletGeometry;
                    part 'NF Lenslet Array' : LensletArray;
                    part 'NF Lenslet Focal Propagation' : FresnelFFTPropagation;
                    part 'NF Detector' : DetectorCore;
                    part 'NF WFS Camera' : PhysicalCamera;
                    part 'NF WFS' : ShackHartmannWfs {
                        :>> referencePlane = "NF WFS Pupil";
                        :>> calibration = "mcao-NF-WFS-calibration-pending";
                    }
                    part 'NF Reconstructor' : WeightedLeastSquaresReconstructor {
                        :>> referencePlane = "NF WFS Pupil";
                        :>> calibration = "mcao-NF-WFS-calibration-pending";
                        :>> reconstructionIdentity = "mcao-NF-reconstructor-calibration-pending";
                    }
                    part 'NF Command Mapper' : LinearCommandMapper {
                        :>> mirrors = "NF DM Unit";
                        :>> sizes = 16;
                        :>> planes = "NF WFS Pupil";
                        :>> calibrations = "mcao-NF-WFS-calibration-pending";
                        :>> reconstructionIdentities = "mcao-NF-reconstructor-calibration-pending";
                    }
                    part 'NF Controller' : IntegralMirrorController;
                    connection 'NF return to sensing' connect 'NF return to sensing in' to 'NF Lenslet Array'.fieldIn;
                    connection 'NF return to sensing 2' connect 'NF Lenslet Array'.fieldOut to 'NF Lenslet Focal Propagation'.fieldIn;
                    connection 'NF Detector Calibration binding' connect 'NF Detector Calibration in' to 'NF Detector'.calibrationIn;
                    connection 'NF return to sensing 3' connect 'NF Lenslet Focal Propagation'.fieldOut to 'NF WFS Camera'.fieldIn;
                    connection 'NF beacon camera' connect 'NF WFS Camera'.cameraOut to 'NF WFS'.cameraIn;
                    connection 'NF WFS Calibration binding' connect 'NF WFS Calibration in' to 'NF WFS'.calibrationIn;
                    connection 'NF beacon measurement' connect 'NF WFS'.slopesOut to 'NF Reconstructor'.slopesIn;
                    connection 'NF Reconstructor Calibration binding' connect 'NF Reconstructor Calibration in' to 'NF Reconstructor'.calibrationIn;
                    connection 'NF beacon estimate' connect 'NF Reconstructor'.estimateOut to 'NF Command Mapper'.estimateIn;
                    connection 'NF DM Response Calibration binding' connect 'NF DM Response Calibration in' to 'NF Command Mapper'.calibrationIn;
                    connection 'NF beacon correction' connect 'NF Command Mapper'.correctionOut to 'NF Controller'.correctionIn;
                    connection 'NF DM commands' connect 'NF Controller'.commandsOut to 'NF DM commands out';
                }
                part 'FF Sensing Station' : WfsStationAssembly {
                    port 'FF return to sensing in' : ~FieldPort {
                        doc /* ff_optical_in; delegates existing FF return to sensing; no new optical computation. */
                    }
                    port 'FF Detector Calibration in' : ~CalibrationPort {
                        doc /* ff_calibration_in; delegates existing FF Detector Calibration; no new optical computation. */
                    }
                    port 'FF WFS Calibration in' : ~CalibrationPort {
                        doc /* ff_calibration_in; delegates existing FF WFS Calibration; no new optical computation. */
                    }
                    port 'FF Reconstructor Calibration in' : ~CalibrationPort {
                        doc /* ff_calibration_in; delegates existing FF Reconstructor Calibration; no new optical computation. */
                    }
                    port 'FF DM Response Calibration in' : ~CalibrationPort {
                        doc /* ff_calibration_in; delegates existing FF DM Response Calibration; no new optical computation. */
                    }
                    port 'FF DM commands out' : CommandPort {
                        doc /* ff_command_out; delegates existing FF DM commands; no new optical computation. */
                    }
                    part 'FF Lenslet Geometry' : LensletGeometry;
                    part 'FF Lenslet Array' : LensletArray;
                    part 'FF Lenslet Focal Propagation' : FresnelFFTPropagation;
                    part 'FF Detector' : DetectorCore;
                    part 'FF WFS Camera' : PhysicalCamera;
                    part 'FF WFS' : ShackHartmannWfs {
                        :>> referencePlane = "FF WFS Pupil";
                        :>> calibration = "mcao-FF-WFS-calibration-pending";
                    }
                    part 'FF Reconstructor' : WeightedLeastSquaresReconstructor {
                        :>> referencePlane = "FF WFS Pupil";
                        :>> calibration = "mcao-FF-WFS-calibration-pending";
                        :>> reconstructionIdentity = "mcao-FF-reconstructor-calibration-pending";
                    }
                    part 'FF Command Mapper' : LinearCommandMapper {
                        :>> mirrors = "FF DM Unit";
                        :>> sizes = 16;
                        :>> planes = "FF WFS Pupil";
                        :>> calibrations = "mcao-FF-WFS-calibration-pending";
                        :>> reconstructionIdentities = "mcao-FF-reconstructor-calibration-pending";
                    }
                    part 'FF Controller' : IntegralMirrorController;
                    connection 'FF return to sensing' connect 'FF return to sensing in' to 'FF Lenslet Array'.fieldIn;
                    connection 'FF return to sensing 2' connect 'FF Lenslet Array'.fieldOut to 'FF Lenslet Focal Propagation'.fieldIn;
                    connection 'FF Detector Calibration binding' connect 'FF Detector Calibration in' to 'FF Detector'.calibrationIn;
                    connection 'FF return to sensing 3' connect 'FF Lenslet Focal Propagation'.fieldOut to 'FF WFS Camera'.fieldIn;
                    connection 'FF beacon camera' connect 'FF WFS Camera'.cameraOut to 'FF WFS'.cameraIn;
                    connection 'FF WFS Calibration binding' connect 'FF WFS Calibration in' to 'FF WFS'.calibrationIn;
                    connection 'FF beacon measurement' connect 'FF WFS'.slopesOut to 'FF Reconstructor'.slopesIn;
                    connection 'FF Reconstructor Calibration binding' connect 'FF Reconstructor Calibration in' to 'FF Reconstructor'.calibrationIn;
                    connection 'FF beacon estimate' connect 'FF Reconstructor'.estimateOut to 'FF Command Mapper'.estimateIn;
                    connection 'FF DM Response Calibration binding' connect 'FF DM Response Calibration in' to 'FF Command Mapper'.calibrationIn;
                    connection 'FF beacon correction' connect 'FF Command Mapper'.correctionOut to 'FF Controller'.correctionIn;
                    connection 'FF DM commands' connect 'FF Controller'.commandsOut to 'FF DM commands out';
                }
                connection 'NF return to sensing' connect 'NF return to sensing in' to 'NF Sensing Station'.'NF return to sensing in';
                connection 'NF Detector Calibration binding' connect 'NF Detector Calibration in' to 'NF Sensing Station'.'NF Detector Calibration in';
                connection 'NF WFS Calibration binding' connect 'NF WFS Calibration in' to 'NF Sensing Station'.'NF WFS Calibration in';
                connection 'NF Reconstructor Calibration binding' connect 'NF Reconstructor Calibration in' to 'NF Sensing Station'.'NF Reconstructor Calibration in';
                connection 'NF DM Response Calibration binding' connect 'NF DM Response Calibration in' to 'NF Sensing Station'.'NF DM Response Calibration in';
                connection 'NF DM commands' connect 'NF Sensing Station'.'NF DM commands out' to 'NF DM commands out';
                connection 'FF return to sensing' connect 'FF return to sensing in' to 'FF Sensing Station'.'FF return to sensing in';
                connection 'FF Detector Calibration binding' connect 'FF Detector Calibration in' to 'FF Sensing Station'.'FF Detector Calibration in';
                connection 'FF WFS Calibration binding' connect 'FF WFS Calibration in' to 'FF Sensing Station'.'FF WFS Calibration in';
                connection 'FF Reconstructor Calibration binding' connect 'FF Reconstructor Calibration in' to 'FF Sensing Station'.'FF Reconstructor Calibration in';
                connection 'FF DM Response Calibration binding' connect 'FF DM Response Calibration in' to 'FF Sensing Station'.'FF DM Response Calibration in';
                connection 'FF DM commands' connect 'FF Sensing Station'.'FF DM commands out' to 'FF DM commands out';
            }
            part 'Beacon Scoring' : EvaluationAssembly {
                port 'Corrected NF return in' : ~FieldPort {
                    doc /* nf_optical_in; delegates existing Corrected NF return; no new optical computation. */
                }
                port 'NF Beacon Score metrics out' : MetricsPort {
                    doc /* nf_metrics_out; delegates existing NF Beacon Score metrics; no new optical computation. */
                }
                port 'Corrected FF return in' : ~FieldPort {
                    doc /* ff_optical_in; delegates existing Corrected FF return; no new optical computation. */
                }
                port 'FF Beacon Score metrics out' : MetricsPort {
                    doc /* ff_metrics_out; delegates existing FF Beacon Score metrics; no new optical computation. */
                }
                port 'Corrected beacons in' : ~BeamBundlePort {
                    in item :>> fields = ('NF Beacon Score'.fieldIn.value, 'FF Beacon Score'.fieldIn.value);
                }
                part 'NF Beacon Score' : NativeFieldMetrics;
                part 'FF Beacon Score' : NativeFieldMetrics;
                connection 'Corrected NF return' connect 'Corrected NF return in' to 'NF Beacon Score'.fieldIn;
                connection 'NF Beacon Score metrics' connect 'NF Beacon Score'.metricsOut to 'NF Beacon Score metrics out';
                connection 'Corrected FF return' connect 'Corrected FF return in' to 'FF Beacon Score'.fieldIn;
                connection 'FF Beacon Score metrics' connect 'FF Beacon Score'.metricsOut to 'FF Beacon Score metrics out';
            }
            part 'Simulation Support' : SimulationSupport {
                port 'Primary Scoring metrics in' : ~MetricsPort {
                    doc /* primary_metrics_in; delegates existing Primary Scoring metrics; no new optical computation. */
                }
                port 'NF Beacon Score metrics in' : ~MetricsPort {
                    doc /* nf_metrics_in; delegates existing NF Beacon Score metrics; no new optical computation. */
                }
                port 'FF Beacon Score metrics in' : ~MetricsPort {
                    doc /* ff_metrics_in; delegates existing FF Beacon Score metrics; no new optical computation. */
                }
                part 'Optical FFT' : FftSolverCufft;
                part 'Wavefront Modes' : ZernikeWavefrontBasis {
                    :>> degree = 4;
                    :>> radius_m = 6.0E-4;
                }
                part 'Mirror Influence Basis' : GaussianInfluenceBasis {
                    :>> columns = 4;
                    :>> rows = 4;
                    :>> pitch_m = 2.666666666666667E-4;
                    :>> sigma_m = 2.3333333333333333E-4;
                }
                part 'Primary Beam Score Pinned Reference' : PinnedNominalFieldSource {
                    :>> filename = AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'.'Simulation Assets'.'Primary Beam Score Clear-Path Reference'.uri;
                    :>> planeName = "Primary Beam Score Plane";
                }
                part 'Primary Beam Score Recorder' : FieldMetricsWriter {
                    :>> filename = "mcao-primary_score.csv";
                }
                part 'NF Beacon Score Pinned Reference' : PinnedNominalFieldSource {
                    :>> filename = AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'.'Simulation Assets'.'NF Beacon Score Clear-Path Reference'.uri;
                    :>> planeName = "NF Beacon Score Plane";
                }
                part 'NF Beacon Score Recorder' : FieldMetricsWriter {
                    :>> filename = "mcao-NF_score.csv";
                }
                part 'NF Measurement Audit' : SHMeasurementAudit;
                part 'NF Pinned Nominal Field' : PinnedNominalFieldSource {
                    :>> filename = AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'.'Simulation Assets'.'NF Nominal Pupil Reference'.uri;
                    :>> planeName = "NF WFS Pupil";
                }
                part 'NF Wavefront Audit' : WavefrontExposureAudit {
                    :>> truthPlane = "NF WFS Pupil";
                    :>> nominalPlane = "NF WFS Pupil";
                    :>> measurementPlane = "NF WFS Pupil";
                    :>> nominalIdentity = "mcao-NF-nominal-pupil-pending";
                }
                part 'NF Error Recorder' : ExposureAuditWriter {
                    :>> filename = "mcao-nf-errors.csv";
                }
                part 'FF Beacon Score Pinned Reference' : PinnedNominalFieldSource {
                    :>> filename = AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'.'Simulation Assets'.'FF Beacon Score Clear-Path Reference'.uri;
                    :>> planeName = "FF Beacon Score Plane";
                }
                part 'FF Beacon Score Recorder' : FieldMetricsWriter {
                    :>> filename = "mcao-FF_score.csv";
                }
                part 'FF Measurement Audit' : SHMeasurementAudit;
                part 'FF Pinned Nominal Field' : PinnedNominalFieldSource {
                    :>> filename = AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'.'Simulation Assets'.'FF Nominal Pupil Reference'.uri;
                    :>> planeName = "FF WFS Pupil";
                }
                part 'FF Wavefront Audit' : WavefrontExposureAudit {
                    :>> truthPlane = "FF WFS Pupil";
                    :>> nominalPlane = "FF WFS Pupil";
                    :>> measurementPlane = "FF WFS Pupil";
                    :>> nominalIdentity = "mcao-FF-nominal-pupil-pending";
                }
                part 'FF Error Recorder' : ExposureAuditWriter {
                    :>> filename = "mcao-ff-errors.csv";
                }
                connection 'Primary Scoring metrics' connect 'Primary Scoring metrics in' to 'Primary Beam Score Recorder'.metricsIn;
                connection 'NF Beacon Score metrics' connect 'NF Beacon Score metrics in' to 'NF Beacon Score Recorder'.metricsIn;
                connection 'FF Beacon Score metrics' connect 'FF Beacon Score metrics in' to 'FF Beacon Score Recorder'.metricsIn;
            }
            part 'Simulation Assets' : SimulationAssetCollection {
                port 'NF Detector Calibration out' : CalibrationPort {
                    doc /* nf_calibration_out; delegates existing NF Detector Calibration; no new optical computation. */
                }
                port 'NF WFS Calibration out' : CalibrationPort {
                    doc /* nf_calibration_out; delegates existing NF WFS Calibration; no new optical computation. */
                }
                port 'NF Reconstructor Calibration out' : CalibrationPort {
                    doc /* nf_calibration_out; delegates existing NF Reconstructor Calibration; no new optical computation. */
                }
                port 'NF DM Response Calibration out' : CalibrationPort {
                    doc /* nf_calibration_out; delegates existing NF DM Response Calibration; no new optical computation. */
                }
                port 'FF Detector Calibration out' : CalibrationPort {
                    doc /* ff_calibration_out; delegates existing FF Detector Calibration; no new optical computation. */
                }
                port 'FF WFS Calibration out' : CalibrationPort {
                    doc /* ff_calibration_out; delegates existing FF WFS Calibration; no new optical computation. */
                }
                port 'FF Reconstructor Calibration out' : CalibrationPort {
                    doc /* ff_calibration_out; delegates existing FF Reconstructor Calibration; no new optical computation. */
                }
                port 'FF DM Response Calibration out' : CalibrationPort {
                    doc /* ff_calibration_out; delegates existing FF DM Response Calibration; no new optical computation. */
                }
                part 'Layout Manifest' : LayoutManifest {
                    :>> uri = "layouts/mcao/layout.json";
                    :>> version = "1.0.0";
                    :>> status = "draft";
                    :>> schemaVersion = "glue-layout-v1";
                    :>> layoutIdentifier = "mcao";
                    :>> calibrationFiles = ('Simulation Assets'.'NF Detector Calibration', 'Simulation Assets'.'NF WFS Calibration',
                                            'Simulation Assets'.'NF Reconstructor Calibration', 'Simulation Assets'.'NF DM Response Calibration',
                                            'Simulation Assets'.'FF Detector Calibration', 'Simulation Assets'.'FF WFS Calibration',
                                            'Simulation Assets'.'FF Reconstructor Calibration', 'Simulation Assets'.'FF DM Response Calibration');

                    :>> nominalFields = ('Simulation Assets'.'Primary Beam Score Clear-Path Reference', 'Simulation Assets'.'NF Beacon Score Clear-Path Reference',
                                         'Simulation Assets'.'NF Nominal Pupil Reference', 'Simulation Assets'.'FF Beacon Score Clear-Path Reference',
                                         'Simulation Assets'.'FF Nominal Pupil Reference');
                }
                part 'Glue XML Template' : GlueXmlTemplate {
                    :>> uri = "layouts/mcao/template.xml";
                    :>> version = "pending";
                    :>> status = "unresolved";
                    :>> layoutIdentifier = "mcao";
                }
                part 'Primary Beam Score Clear-Path Reference' : NominalFieldResource {
                    :>> referencePlane = "Primary Beam Score Plane";
                    :>> calibrationIdentifier = "mcao-primary_score-clear-reference-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> uri = "layouts/mcao/nominal/primary-beam-score.bin";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'NF Beacon Score Clear-Path Reference' : NominalFieldResource {
                    :>> referencePlane = "NF Beacon Score Plane";
                    :>> calibrationIdentifier = "mcao-NF_score-clear-reference-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> uri = "layouts/mcao/nominal/nf-beacon-score.bin";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'NF Detector Calibration' : DetectorCalibrationResource {
                    :>> unitIdentifier = "NF-WFS-unit";
                    :>> calibrationIdentifier = "mcao-NF-detector-calibration-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> nativeInputNames = ("pixelPitch_m", "qe", "fullWell_e", "readNoise_e", "darkCurrent_e_s", "nativeAdcBits", "prnuSigma", "dsnuSigma_e",
                                            "adcBiasAdu", "diffusionSigmaPx", "columnFpnSigma", "ambientIrradiance", "fluoroFreq_Hz", "fluoroModAmp", "fluoroPhase_rad");

                    :>> uri = "layouts/mcao/calibrations/nf-detector.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'NF WFS Calibration' : WfsCalibrationResource {
                    :>> unitIdentifier = "NF-WFS-unit";
                    :>> calibrationIdentifier = "mcao-NF-WFS-calibration-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> nativeInputNames = ("referencePlane", "calibration", "biasAdu", "backgroundAdu", "electronsPerAdu", "readNoiseElectrons", "minimumFluxAdu",
                                            "varianceFloor", "maximumLinearAdu", "referenceX_m", "referenceY_m", "enabledSubapertures");

                    :>> uri = "layouts/mcao/calibrations/nf-wfs.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'NF Reconstructor Calibration' : ReconstructorCalibrationResource {
                    :>> unitIdentifier = "NF-WFS-unit";
                    :>> calibrationIdentifier = "mcao-NF-reconstructor-calibration-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> nativeInputNames = ("referencePlane", "calibration", "reconstructionIdentity", "regularization", "processingLatency_s", "maxPending",
                    "response");

                    :>> uri = "layouts/mcao/calibrations/nf-reconstructor.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'NF DM Response Calibration' : ControlCalibrationResource {
                    :>> unitIdentifier = "NF DM Unit";
                    :>> calibrationIdentifier = "mcao-NF-DM-response-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> nativeInputNames = ("planes", "basisIdentities", "calibrations", "reconstructionIdentities", "mirrors", "mirrorBasisIdentities", "sizes",
                                            "response", "reference_m", "variances_m2", "objectivePupilDiameters_m", "objectiveCenterX_m", "objectiveCenterY_m",
                                            "objectivePlaneWeights", "objectiveSamplesAcross", "requireFullAuthority", "regularization", "maxSkew_s", "maxAge_s");

                    :>> uri = "layouts/mcao/calibrations/nf-dm-response.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'NF Nominal Pupil Reference' : NominalFieldResource {
                    :>> referencePlane = "NF WFS Pupil";
                    :>> unitIdentifier = "NF-WFS-unit";
                    :>> calibrationIdentifier = "mcao-NF-nominal-pupil-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> uri = "layouts/mcao/nominal/nf-wfs-pupil.bin";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF Beacon Score Clear-Path Reference' : NominalFieldResource {
                    :>> referencePlane = "FF Beacon Score Plane";
                    :>> calibrationIdentifier = "mcao-FF_score-clear-reference-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> uri = "layouts/mcao/nominal/ff-beacon-score.bin";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF Detector Calibration' : DetectorCalibrationResource {
                    :>> unitIdentifier = "FF-WFS-unit";
                    :>> calibrationIdentifier = "mcao-FF-detector-calibration-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> nativeInputNames = ("pixelPitch_m", "qe", "fullWell_e", "readNoise_e", "darkCurrent_e_s", "nativeAdcBits", "prnuSigma", "dsnuSigma_e",
                                            "adcBiasAdu", "diffusionSigmaPx", "columnFpnSigma", "ambientIrradiance", "fluoroFreq_Hz", "fluoroModAmp", "fluoroPhase_rad");

                    :>> uri = "layouts/mcao/calibrations/ff-detector.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF WFS Calibration' : WfsCalibrationResource {
                    :>> unitIdentifier = "FF-WFS-unit";
                    :>> calibrationIdentifier = "mcao-FF-WFS-calibration-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> nativeInputNames = ("referencePlane", "calibration", "biasAdu", "backgroundAdu", "electronsPerAdu", "readNoiseElectrons", "minimumFluxAdu",
                                            "varianceFloor", "maximumLinearAdu", "referenceX_m", "referenceY_m", "enabledSubapertures");

                    :>> uri = "layouts/mcao/calibrations/ff-wfs.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF Reconstructor Calibration' : ReconstructorCalibrationResource {
                    :>> unitIdentifier = "FF-WFS-unit";
                    :>> calibrationIdentifier = "mcao-FF-reconstructor-calibration-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> nativeInputNames = ("referencePlane", "calibration", "reconstructionIdentity", "regularization", "processingLatency_s", "maxPending",
                    "response");

                    :>> uri = "layouts/mcao/calibrations/ff-reconstructor.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF DM Response Calibration' : ControlCalibrationResource {
                    :>> unitIdentifier = "FF DM Unit";
                    :>> calibrationIdentifier = "mcao-FF-DM-response-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> nativeInputNames = ("planes", "basisIdentities", "calibrations", "reconstructionIdentities", "mirrors", "mirrorBasisIdentities", "sizes",
                                            "response", "reference_m", "variances_m2", "objectivePupilDiameters_m", "objectiveCenterX_m", "objectiveCenterY_m",
                                            "objectivePlaneWeights", "objectiveSamplesAcross", "requireFullAuthority", "regularization", "maxSkew_s", "maxAge_s");

                    :>> uri = "layouts/mcao/calibrations/ff-dm-response.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF Nominal Pupil Reference' : NominalFieldResource {
                    :>> referencePlane = "FF WFS Pupil";
                    :>> unitIdentifier = "FF-WFS-unit";
                    :>> calibrationIdentifier = "mcao-FF-nominal-pupil-pending";
                    :>> validOpticalConfiguration = "MCAO Testbed";
                    :>> uri = "layouts/mcao/nominal/ff-wfs-pupil.bin";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                connection 'NF Detector Calibration binding' connect 'NF Detector Calibration'.calibrationOut to 'NF Detector Calibration out';
                connection 'NF WFS Calibration binding' connect 'NF WFS Calibration'.calibrationOut to 'NF WFS Calibration out';
                connection 'NF Reconstructor Calibration binding' connect 'NF Reconstructor Calibration'.calibrationOut to 'NF Reconstructor Calibration out';
                connection 'NF DM Response Calibration binding' connect 'NF DM Response Calibration'.calibrationOut to 'NF DM Response Calibration out';
                connection 'FF Detector Calibration binding' connect 'FF Detector Calibration'.calibrationOut to 'FF Detector Calibration out';
                connection 'FF WFS Calibration binding' connect 'FF WFS Calibration'.calibrationOut to 'FF WFS Calibration out';
                connection 'FF Reconstructor Calibration binding' connect 'FF Reconstructor Calibration'.calibrationOut to 'FF Reconstructor Calibration out';
                connection 'FF DM Response Calibration binding' connect 'FF DM Response Calibration'.calibrationOut to 'FF DM Response Calibration out';
            }
            bind layoutManifest = 'Simulation Assets'.'Layout Manifest';
            bind xmlTemplate = 'Simulation Assets'.'Glue XML Template';
            assert constraint {
                size(Turbulence.'Primary NF Turbulence Pass Phase Views') == size(Turbulence.'NF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'Primary NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'NF Turbulence'.layers#(i)
                }
            }
            assert constraint {
                (1..size(Turbulence.'Primary NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ?
                            Turbulence.'NF Turbulence'.layerPositions_m#(1) else Turbulence.'NF Turbulence'.layerPositions_m#(i) -
                                    Turbulence.'NF Turbulence'.layerPositions_m#(i - 1))
                }
            }
            assert constraint {
                size(Turbulence.'Primary FF Turbulence Pass Phase Views') == size(Turbulence.'FF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'Primary FF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary FF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'FF Turbulence'.layers#(i)
                }
            }
            assert constraint {
                (1..size(Turbulence.'Primary FF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary FF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ?
                            Turbulence.'FF Turbulence'.layerPositions_m#(1) else Turbulence.'FF Turbulence'.layerPositions_m#(i) -
                                    Turbulence.'FF Turbulence'.layerPositions_m#(i - 1))
                }
            }
            assert constraint {
                size(Turbulence.'NF Beacon NF Turbulence Pass Phase Views') == size(Turbulence.'NF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'NF Beacon NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'NF Beacon NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'NF Turbulence'.layers#(size(Turbulence.'NF Turbulence'.layers) -
                            i + 1)
                }
            }
            assert constraint {
                (1..size(Turbulence.'NF Beacon NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'NF Beacon NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ? Turbulence.'NF Turbulence'.length_m -
                            Turbulence.'NF Turbulence'.layerPositions_m#(size(Turbulence.'NF Turbulence'.layers)) else
                                    Turbulence.'NF Turbulence'.layerPositions_m#(size(Turbulence.'NF Turbulence'.layers) - i + 2) -
                                            Turbulence.'NF Turbulence'.layerPositions_m#(size(Turbulence.'NF Turbulence'.layers) - i + 1))
                }
            }
            assert constraint {
                size(Turbulence.'FF Beacon FF Turbulence Pass Phase Views') == size(Turbulence.'FF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'FF Beacon FF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'FF Beacon FF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'FF Turbulence'.layers#(size(Turbulence.'FF Turbulence'.layers) -
                            i + 1)
                }
            }
            assert constraint {
                (1..size(Turbulence.'FF Beacon FF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'FF Beacon FF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ? Turbulence.'FF Turbulence'.length_m -
                            Turbulence.'FF Turbulence'.layerPositions_m#(size(Turbulence.'FF Turbulence'.layers)) else
                                    Turbulence.'FF Turbulence'.layerPositions_m#(size(Turbulence.'FF Turbulence'.layers) - i + 2) -
                                            Turbulence.'FF Turbulence'.layerPositions_m#(size(Turbulence.'FF Turbulence'.layers) - i + 1))
                }
            }
            assert constraint {
                size(Turbulence.'FF Beacon NF Turbulence Pass Phase Views') == size(Turbulence.'NF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'FF Beacon NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'FF Beacon NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'NF Turbulence'.layers#(size(Turbulence.'NF Turbulence'.layers) -
                            i + 1)
                }
            }
            assert constraint {
                (1..size(Turbulence.'FF Beacon NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'FF Beacon NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ? Turbulence.'NF Turbulence'.length_m -
                            Turbulence.'NF Turbulence'.layerPositions_m#(size(Turbulence.'NF Turbulence'.layers)) else
                                    Turbulence.'NF Turbulence'.layerPositions_m#(size(Turbulence.'NF Turbulence'.layers) - i + 2) -
                                            Turbulence.'NF Turbulence'.layerPositions_m#(size(Turbulence.'NF Turbulence'.layers) - i + 1))
                }
            }
            bind 'Simulation Assets'.'Layout Manifest'.xmlTemplate = 'Simulation Assets'.'Glue XML Template';
            bind Turbulence.'NF Turbulence'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'FF Turbulence'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'NF DM Unit'.basis = 'Simulation Support'.'Mirror Influence Basis';
            bind 'Corrective Optics'.'FF DM Unit'.basis = 'Simulation Support'.'Mirror Influence Basis';
            bind 'Primary Source'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Source Conditioner'.inputField = 'Primary Source';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Source Conditioner'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Pass through FF DM'.inputField = 'Corrective Optics'.'Primary Correction Train'.'Primary Source Conditioner';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Pass through FF DM'.surface = 'Corrective Optics'.'FF DM Unit';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Relay Input'.inputField = 'Corrective Optics'.'Primary Correction Train'.'Primary Pass through FF DM';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Relay Input'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Conjugate Relay Lens'.inputField = 'Corrective Optics'.'Primary Correction Train'.'Primary Relay Input';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Conjugate Relay Lens'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Relay Output'.inputField = 'Corrective Optics'.'Primary Correction Train'.'Primary Conjugate Relay Lens';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Relay Output'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Pass through NF DM'.inputField = 'Corrective Optics'.'Primary Correction Train'.'Primary Relay Output';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Pass through NF DM'.surface = 'Corrective Optics'.'NF DM Unit';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Launch Lens'.inputField = 'Corrective Optics'.'Primary Correction Train'.'Primary Propagation to Launch Lens';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Launch Lens'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'Primary NF Turbulence Pass'.inputField = 'Corrective Optics'.'Primary Correction Train'.'Primary Launch Lens';
            bind Turbulence.'Primary NF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'Primary NF Turbulence Pass'.dz = Turbulence.'NF Turbulence'.length_m;
            bind Turbulence.'Primary NF Turbulence Pass'.phasePerturbations = Turbulence.'Primary NF Turbulence Pass Phase Views';
            bind Turbulence.'Primary FF Turbulence Pass'.inputField = Turbulence.'Primary NF Turbulence Pass';
            bind Turbulence.'Primary FF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'Primary FF Turbulence Pass'.dz = Turbulence.'FF Turbulence'.length_m;
            bind Turbulence.'Primary FF Turbulence Pass'.phasePerturbations = Turbulence.'Primary FF Turbulence Pass Phase Views';
            bind 'Primary Scoring'.inputField = Turbulence.'Primary FF Turbulence Pass';
            bind 'Simulation Support'.'Primary Beam Score Pinned Reference'.nominalData = 'Simulation Assets'.'Primary Beam Score Clear-Path Reference';
            bind 'Primary Scoring'.referenceField = 'Simulation Support'.'Primary Beam Score Pinned Reference';
            bind 'Simulation Support'.'Primary Beam Score Recorder'.metrics = 'Primary Scoring';
            bind 'Beacon Sources'.'NF BIL'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'NF Beacon NF Turbulence Pass'.inputField = 'Beacon Sources'.'NF BIL';
            bind Turbulence.'NF Beacon NF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'NF Beacon NF Turbulence Pass'.dz = Turbulence.'NF Turbulence'.length_m;
            bind Turbulence.'NF Beacon NF Turbulence Pass'.phasePerturbations = Turbulence.'NF Beacon NF Turbulence Pass Phase Views';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF Return Launch Lens'.inputField = Turbulence.'NF Beacon NF Turbulence Pass';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF Return Launch Lens'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF Return to Aperture DM'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF Return Launch Lens';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF Return to Aperture DM'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF Return Pass through NF DM'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF Return to Aperture DM';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF Return Pass through NF DM'.surface = 'Corrective Optics'.'NF DM Unit';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Input'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF Return Pass through NF DM';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Input'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Lens A'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Input';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Lens A'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Middle'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Lens A';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Middle'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Lens B'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Middle';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Lens B'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Output'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Lens B';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Output'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Pupil Collimator'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Relay Output';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Pupil Collimator'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF Receiver Splitter'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Pupil Collimator';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Port'.splitter = 'Corrective Optics'.'NF Return Correction Train'.'NF Receiver Splitter';
            bind 'Corrective Optics'.'NF Return Correction Train'.'NF Score Port'.splitter = 'Corrective Optics'.'NF Return Correction Train'.'NF Receiver Splitter';
            bind 'Beacon Scoring'.'NF Beacon Score'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF Score Port';
            bind 'Simulation Support'.'NF Beacon Score Pinned Reference'.nominalData = 'Simulation Assets'.'NF Beacon Score Clear-Path Reference';
            bind 'Beacon Scoring'.'NF Beacon Score'.referenceField = 'Simulation Support'.'NF Beacon Score Pinned Reference';
            bind 'Simulation Support'.'NF Beacon Score Recorder'.metrics = 'Beacon Scoring'.'NF Beacon Score';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Lenslet Array'.inputField = 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Port';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Lenslet Array'.geometry = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Lenslet Geometry';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Lenslet Focal Propagation'.inputField = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Lenslet Array';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Lenslet Focal Propagation'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Simulation Assets'.'NF Detector Calibration'.targetModel = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Detector';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS Camera'.propagation = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Lenslet Focal Propagation';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS Camera'.detectorCore = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Detector';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS'.camera = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS Camera';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS'.geometry = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Lenslet Geometry';
            bind 'Simulation Assets'.'NF WFS Calibration'.targetModel = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Reconstructor'.sensor = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Reconstructor'.basis = 'Simulation Support'.'Wavefront Modes';
            bind 'Simulation Assets'.'NF Reconstructor Calibration'.targetModel = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Reconstructor';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Command Mapper'.estimators = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Reconstructor';
            bind 'Simulation Assets'.'NF DM Response Calibration'.targetModel = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Command Mapper';
            bind 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Controller'.mapper = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Command Mapper';
            bind 'Corrective Optics'.'NF DM Unit'.commands = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Controller';
            bind 'Simulation Support'.'NF Measurement Audit'.sensor = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS';
            bind 'Simulation Support'.'NF Measurement Audit'.camera = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS Camera';
            bind 'Simulation Support'.'NF Pinned Nominal Field'.nominalData = 'Simulation Assets'.'NF Nominal Pupil Reference';
            bind 'Simulation Support'.'NF Wavefront Audit'.truthField = 'Corrective Optics'.'NF Return Correction Train'.'NF WFS Port';
            bind 'Simulation Support'.'NF Wavefront Audit'.nominalField = 'Simulation Support'.'NF Pinned Nominal Field';
            bind 'Simulation Support'.'NF Wavefront Audit'.camera = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS Camera';
            bind 'Simulation Support'.'NF Wavefront Audit'.reconstructor = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF Reconstructor';
            bind 'Simulation Support'.'NF Wavefront Audit'.sensor = 'Wavefront Sensing and Control'.'NF Sensing Station'.'NF WFS';
            bind 'Simulation Support'.'NF Wavefront Audit'.basis = 'Simulation Support'.'Wavefront Modes';
            bind 'Simulation Support'.'NF Error Recorder'.measurementAudit = 'Simulation Support'.'NF Measurement Audit';
            bind 'Simulation Support'.'NF Error Recorder'.wavefrontAudit = 'Simulation Support'.'NF Wavefront Audit';
            bind 'Beacon Sources'.'FF BIL'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'FF Beacon FF Turbulence Pass'.inputField = 'Beacon Sources'.'FF BIL';
            bind Turbulence.'FF Beacon FF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'FF Beacon FF Turbulence Pass'.dz = Turbulence.'FF Turbulence'.length_m;
            bind Turbulence.'FF Beacon FF Turbulence Pass'.phasePerturbations = Turbulence.'FF Beacon FF Turbulence Pass Phase Views';
            bind Turbulence.'FF Beacon NF Turbulence Pass'.inputField = Turbulence.'FF Beacon FF Turbulence Pass';
            bind Turbulence.'FF Beacon NF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'FF Beacon NF Turbulence Pass'.dz = Turbulence.'NF Turbulence'.length_m;
            bind Turbulence.'FF Beacon NF Turbulence Pass'.phasePerturbations = Turbulence.'FF Beacon NF Turbulence Pass Phase Views';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Launch Lens'.inputField = Turbulence.'FF Beacon NF Turbulence Pass';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Launch Lens'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return to Aperture DM'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF Return Launch Lens';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return to Aperture DM'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Pass through NF DM'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF Return to Aperture DM';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Pass through NF DM'.surface = 'Corrective Optics'.'NF DM Unit';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Relay Input'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF Return Pass through NF DM';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Relay Input'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Conjugate Relay Lens'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF Return Relay Input';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Conjugate Relay Lens'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Relay Output'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF Return Conjugate Relay Lens';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Relay Output'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Pass through FF DM'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF Return Relay Output';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Pass through FF DM'.surface = 'Corrective Optics'.'FF DM Unit';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Input'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF Return Pass through FF DM';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Input'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Lens A'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Input';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Lens A'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Middle'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Lens A';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Middle'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Lens B'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Middle';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Lens B'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Output'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Lens B';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Output'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Pupil Collimator'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Relay Output';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Pupil Collimator'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Receiver Splitter'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Pupil Collimator';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Port'.splitter = 'Corrective Optics'.'FF Return Correction Train'.'FF Receiver Splitter';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Score Port'.splitter = 'Corrective Optics'.'FF Return Correction Train'.'FF Receiver Splitter';
            bind 'Beacon Scoring'.'FF Beacon Score'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF Score Port';
            bind 'Simulation Support'.'FF Beacon Score Pinned Reference'.nominalData = 'Simulation Assets'.'FF Beacon Score Clear-Path Reference';
            bind 'Beacon Scoring'.'FF Beacon Score'.referenceField = 'Simulation Support'.'FF Beacon Score Pinned Reference';
            bind 'Simulation Support'.'FF Beacon Score Recorder'.metrics = 'Beacon Scoring'.'FF Beacon Score';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Array'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Port';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Array'.geometry = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Geometry';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Focal Propagation'.inputField = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Array';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Focal Propagation'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Simulation Assets'.'FF Detector Calibration'.targetModel = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Detector';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS Camera'.propagation = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Focal Propagation';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS Camera'.detectorCore = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Detector';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS'.camera = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS Camera';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS'.geometry = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Geometry';
            bind 'Simulation Assets'.'FF WFS Calibration'.targetModel = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Reconstructor'.sensor = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Reconstructor'.basis = 'Simulation Support'.'Wavefront Modes';
            bind 'Simulation Assets'.'FF Reconstructor Calibration'.targetModel = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Reconstructor';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Command Mapper'.estimators = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Reconstructor';
            bind 'Simulation Assets'.'FF DM Response Calibration'.targetModel = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Command Mapper';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Controller'.mapper = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Command Mapper';
            bind 'Corrective Optics'.'FF DM Unit'.commands = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Controller';
            bind 'Simulation Support'.'FF Measurement Audit'.sensor = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS';
            bind 'Simulation Support'.'FF Measurement Audit'.camera = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS Camera';
            bind 'Simulation Support'.'FF Pinned Nominal Field'.nominalData = 'Simulation Assets'.'FF Nominal Pupil Reference';
            bind 'Simulation Support'.'FF Wavefront Audit'.truthField = 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Port';
            bind 'Simulation Support'.'FF Wavefront Audit'.nominalField = 'Simulation Support'.'FF Pinned Nominal Field';
            bind 'Simulation Support'.'FF Wavefront Audit'.camera = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS Camera';
            bind 'Simulation Support'.'FF Wavefront Audit'.reconstructor = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Reconstructor';
            bind 'Simulation Support'.'FF Wavefront Audit'.sensor = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS';
            bind 'Simulation Support'.'FF Wavefront Audit'.basis = 'Simulation Support'.'Wavefront Modes';
            bind 'Simulation Support'.'FF Error Recorder'.measurementAudit = 'Simulation Support'.'FF Measurement Audit';
            bind 'Simulation Support'.'FF Error Recorder'.wavefrontAudit = 'Simulation Support'.'FF Wavefront Audit';
            connection 'Detail Primary beam to correction' connect 'Primary Source'.fieldOut to 'Corrective Optics'.'Primary beam to correction in';
            connection 'Detail Primary beam to turbulence' connect 'Corrective Optics'.'Primary beam to turbulence out' to Turbulence.'Primary beam to turbulence in';
            connection 'Detail Primary beam return from turbulence' connect Turbulence.'Primary beam return from turbulence out' to 'Primary Scoring'.fieldIn;
            connection 'Detail Primary Scoring metrics' connect 'Primary Scoring'.metricsOut to 'Simulation Support'.'Primary Scoring metrics in';
            connection 'Detail NF beacon to turbulence' connect 'Beacon Sources'.'NF beacon to turbulence out' to Turbulence.'NF beacon to turbulence in';
            connection 'Detail NF return to correction' connect Turbulence.'NF return to correction out' to 'Corrective Optics'.'NF return to correction in';
            connection 'Detail Corrected NF return' connect 'Corrective Optics'.'Corrected NF return out' to 'Beacon Scoring'.'Corrected NF return in';
            connection 'Detail NF Beacon Score metrics' connect 'Beacon Scoring'.'NF Beacon Score metrics out' to 'Simulation Support'.'NF Beacon Score metrics in';
            connection 'Detail NF return to sensing' connect 'Corrective Optics'.'NF return to sensing out' to 'Wavefront Sensing and Control'.'NF return to sensing in';
            connection 'Detail NF Detector Calibration binding'
                    connect 'Simulation Assets'.'NF Detector Calibration out'
                    to 'Wavefront Sensing and Control'.'NF Detector Calibration in';

            connection 'Detail NF WFS Calibration binding'
                    connect 'Simulation Assets'.'NF WFS Calibration out'
                    to 'Wavefront Sensing and Control'.'NF WFS Calibration in';

            connection 'Detail NF Reconstructor Calibration binding'
                    connect 'Simulation Assets'.'NF Reconstructor Calibration out'
                    to 'Wavefront Sensing and Control'.'NF Reconstructor Calibration in';

            connection 'Detail NF DM Response Calibration binding'
                    connect 'Simulation Assets'.'NF DM Response Calibration out'
                    to 'Wavefront Sensing and Control'.'NF DM Response Calibration in';

            connection 'Detail NF DM commands' connect 'Wavefront Sensing and Control'.'NF DM commands out' to 'Corrective Optics'.'NF DM commands in';
            connection 'Detail FF beacon to turbulence' connect 'Beacon Sources'.'FF beacon to turbulence out' to Turbulence.'FF beacon to turbulence in';
            connection 'Detail FF return to correction' connect Turbulence.'FF return to correction out' to 'Corrective Optics'.'FF return to correction in';
            connection 'Detail Corrected FF return' connect 'Corrective Optics'.'Corrected FF return out' to 'Beacon Scoring'.'Corrected FF return in';
            connection 'Detail FF Beacon Score metrics' connect 'Beacon Scoring'.'FF Beacon Score metrics out' to 'Simulation Support'.'FF Beacon Score metrics in';
            connection 'Detail FF return to sensing' connect 'Corrective Optics'.'FF return to sensing out' to 'Wavefront Sensing and Control'.'FF return to sensing in';
            connection 'Detail FF Detector Calibration binding'
                    connect 'Simulation Assets'.'FF Detector Calibration out'
                    to 'Wavefront Sensing and Control'.'FF Detector Calibration in';

            connection 'Detail FF WFS Calibration binding'
                    connect 'Simulation Assets'.'FF WFS Calibration out'
                    to 'Wavefront Sensing and Control'.'FF WFS Calibration in';

            connection 'Detail FF Reconstructor Calibration binding'
                    connect 'Simulation Assets'.'FF Reconstructor Calibration out'
                    to 'Wavefront Sensing and Control'.'FF Reconstructor Calibration in';

            connection 'Detail FF DM Response Calibration binding'
                    connect 'Simulation Assets'.'FF DM Response Calibration out'
                    to 'Wavefront Sensing and Control'.'FF DM Response Calibration in';

            connection 'Detail FF DM commands' connect 'Wavefront Sensing and Control'.'FF DM commands out' to 'Corrective Optics'.'FF DM commands in';
            interface 'primary beam' : ScalarFieldLink connect 'Primary Source'.fieldOut to 'Corrective Optics'.'Primary beam in';
            interface 'conditioned beam' : ScalarFieldLink connect 'Corrective Optics'.'Primary beam out' to Turbulence.'Primary beam in';
            interface 'affected beam' : ScalarFieldLink connect Turbulence.'Primary beam out' to 'Primary Scoring'.fieldIn;
            interface 'beacon beams' : BeamBundleLink connect 'Beacon Sources'.'Beacon beams out' to Turbulence.'Beacon beams in';
            interface 'affected beacons' : BeamBundleLink connect Turbulence.'Affected beacons out' to 'Corrective Optics'.'Affected beacons in';
            interface 'beacons to WFS' : BeamBundleLink
                    connect 'Corrective Optics'.'Corrected beacons to sensing'
                    to 'Wavefront Sensing and Control'.'Corrected beacons in';

            interface commands : CommandBundleLink connect 'Wavefront Sensing and Control'.'Mirror commands out' to 'Corrective Optics'.'Mirror commands in';
            interface 'beacons after correction' : BeamBundleLink connect 'Corrective Optics'.'Corrected beacons to scoring' to 'Beacon Scoring'.'Corrected beacons in';
            bind 'Simulation Support'.'Primary Beam Score Pinned Reference'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Simulation Support'.'NF Beacon Score Pinned Reference'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Simulation Support'.'NF Pinned Nominal Field'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Simulation Support'.'FF Beacon Score Pinned Reference'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Simulation Support'.'FF Pinned Nominal Field'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind studyDefinition = AdaptiveOpticsStudy::Studies::'Pilot Study';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Propagation to Launch Lens'.inputField = 'Corrective Optics'.'Primary Correction Train'.'Primary Pass through NF DM';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Propagation to Launch Lens'.fftSolver = 'Simulation Support'.'Optical FFT';
        }
        part 'SCAO Testbed' : OpticalBench {
            doc /* Beam-path configuration: original leaf identities, native values, optical ordering, control and sharing are preserved. Eight typed summary interfaces collect exact existing scalar optical/command publications; independent beam fields are not mixed. Detailed connections remain below the overview. Numerical geometry/calibration remains unqualified. */
            :>> correctionMode = "SCAO";
            :>> idealChannelIsolation = true;
            :>> geometryStatus = "Approved component architecture; calibration and numerical qualification tracked separately";
            :>> scenarioContract = "Environmental scenario and realization seeds are shared across layouts independently of layout, view, template, and calibration identity";
            part 'Primary Source' : GaussianLaserSource {
                :>> wavelength = 1070;
            }
            part 'Primary Scoring' : NativeFieldMetrics;
            part 'Corrective Optics' : CorrectionOptics {
                port 'Primary beam to correction in' : ~FieldPort {
                    doc /* primary_optical_in; delegates existing Primary beam to correction; no new optical computation. */
                }
                port 'Primary beam to turbulence out' : FieldPort {
                    doc /* primary_optical_out; delegates existing Primary beam to turbulence; no new optical computation. */
                }
                port 'FF return to correction in' : ~FieldPort {
                    doc /* ff_optical_in; delegates existing FF return to correction; no new optical computation. */
                }
                port 'Corrected FF return out' : FieldPort {
                    doc /* ff_optical_out; delegates existing Corrected FF return; no new optical computation. */
                }
                port 'FF return to sensing out' : FieldPort {
                    doc /* ff_optical_out; delegates existing FF return to sensing; no new optical computation. */
                }
                port 'FF DM commands in' : ~CommandPort {
                    doc /* shared_command_in; delegates existing FF DM commands; no new optical computation. */
                }
                port 'Primary beam in' : ~FieldPort {
                    in item :>> value = 'Primary Correction Train'.'Primary Pass through Single DM'.fieldIn.value;
                }
                port 'Primary beam out' : FieldPort {
                    out item :>> value = 'Primary Correction Train'.'Primary Pass through Single DM'.fieldOut.value;
                }
                port 'Affected beacons in' : ~BeamBundlePort {
                    in item :>> fields = 'FF Return Correction Train'.'FF Return Pass through Single DM'.fieldIn.value;
                }
                port 'Corrected beacons to sensing' : BeamBundlePort {
                    out item :>> fields = 'FF Return Correction Train'.'FF WFS Port'.fieldOut.value;
                }
                port 'Corrected beacons to scoring' : BeamBundlePort {
                    out item :>> fields = 'FF Return Correction Train'.'FF Score Port'.fieldOut.value;
                }
                port 'Mirror commands in' : ~CommandBundlePort {
                    in item :>> commands = 'Single DM Unit'.commandsIn.value;
                }
                part 'Primary Correction Train' : OpticalTrainAssembly {
                    port 'Primary beam to correction in' : ~FieldPort {
                        doc /* primary_optical_in; delegates existing Primary beam to correction; no new optical computation. */
                    }
                    port 'Single DM Unit surface in' : ~SurfacePort {
                        doc /* primary_reference_in; delegates existing Single DM Unit surface; no new optical computation. */
                    }
                    port 'Primary beam to turbulence out' : FieldPort {
                        doc /* primary_optical_out; delegates existing Primary beam to turbulence; no new optical computation. */
                    }
                    part 'Primary Pass through Single DM' : DeformableMirror;
                    connection 'Primary beam to correction' connect 'Primary beam to correction in' to 'Primary Pass through Single DM'.fieldIn;
                    connection 'Single DM Unit surface' connect 'Single DM Unit surface in' to 'Primary Pass through Single DM'.surfaceIn;
                    connection 'Primary beam to turbulence' connect 'Primary Pass through Single DM'.fieldOut to 'Primary beam to turbulence out';
                }
                part 'FF Return Correction Train' : OpticalTrainAssembly {
                    port 'FF return to correction in' : ~FieldPort {
                        doc /* ff_optical_in; delegates existing FF return to correction; no new optical computation. */
                    }
                    port 'Single DM Unit surface in' : ~SurfacePort {
                        doc /* ff_reference_in; delegates existing Single DM Unit surface; no new optical computation. */
                    }
                    port 'Corrected FF return out' : FieldPort {
                        doc /* ff_optical_out; delegates existing Corrected FF return; no new optical computation. */
                    }
                    port 'FF return to sensing out' : FieldPort {
                        doc /* ff_optical_out; delegates existing FF return to sensing; no new optical computation. */
                    }
                    part 'FF Return Pass through Single DM' : DeformableMirror;
                    part 'FF Receiver Splitter' : BeamSplitter {
                        :>> transmission = 0.8;
                        :>> reflection = 0.2;
                    }
                    part 'FF WFS Port' : BeamSplitterOutput {
                        :>> 'port' = "reflected";
                        :>> planeName = "FF WFS Pupil";
                    }
                    part 'FF Score Port' : BeamSplitterOutput {
                        :>> 'port' = "transmitted";
                        :>> planeName = "FF Beacon Score Plane";
                    }
                    connection 'FF return to correction' connect 'FF return to correction in' to 'FF Return Pass through Single DM'.fieldIn;
                    connection 'Single DM Unit surface' connect 'Single DM Unit surface in' to 'FF Return Pass through Single DM'.surfaceIn;
                    connection 'FF return to correction 2' connect 'FF Return Pass through Single DM'.fieldOut to 'FF Receiver Splitter'.fieldIn;
                    connection 'FF return to correction 3' connect 'FF Receiver Splitter'.reflectedFieldOut to 'FF WFS Port'.splitterFieldIn;
                    connection 'FF return to correction 4' connect 'FF Receiver Splitter'.transmittedFieldOut to 'FF Score Port'.splitterFieldIn;
                    connection 'Corrected FF return' connect 'FF Score Port'.fieldOut to 'Corrected FF return out';
                    connection 'FF return to sensing' connect 'FF WFS Port'.fieldOut to 'FF return to sensing out';
                }
                part 'Single DM Unit' : FirstOrderMirrorSurface {
                    :>> mirror = "Single DM Unit";
                }
                connection 'Primary beam to correction' connect 'Primary beam to correction in' to 'Primary Correction Train'.'Primary beam to correction in';
                connection 'Single DM Unit surface' connect 'Single DM Unit'.surfaceOut to 'Primary Correction Train'.'Single DM Unit surface in';
                connection 'Primary beam to turbulence' connect 'Primary Correction Train'.'Primary beam to turbulence out' to 'Primary beam to turbulence out';
                connection 'FF return to correction' connect 'FF return to correction in' to 'FF Return Correction Train'.'FF return to correction in';
                connection 'Single DM Unit surface 2' connect 'Single DM Unit'.surfaceOut to 'FF Return Correction Train'.'Single DM Unit surface in';
                connection 'Corrected FF return' connect 'FF Return Correction Train'.'Corrected FF return out' to 'Corrected FF return out';
                connection 'FF return to sensing' connect 'FF Return Correction Train'.'FF return to sensing out' to 'FF return to sensing out';
                connection 'FF DM commands' connect 'FF DM commands in' to 'Single DM Unit'.commandsIn;
            }
            part Turbulence : TurbulenceEnvironment {
                port 'Primary beam to turbulence in' : ~FieldPort {
                    doc /* primary_optical_in; delegates existing Primary beam to turbulence; no new optical computation. */
                }
                port 'Primary beam return from turbulence out' : FieldPort {
                    doc /* primary_optical_out; delegates existing Primary beam return from turbulence; no new optical computation. */
                }
                port 'FF beacon to turbulence in' : ~FieldPort {
                    doc /* ff_optical_in; delegates existing FF beacon to turbulence; no new optical computation. */
                }
                port 'FF return to correction out' : FieldPort {
                    doc /* ff_optical_out; delegates existing FF return to correction; no new optical computation. */
                }
                port 'Primary beam in' : ~FieldPort {
                    in item :>> value = 'Primary NF Turbulence Pass'.fieldIn.value;
                }
                port 'Primary beam out' : FieldPort {
                    out item :>> value = 'Primary FF Turbulence Pass'.fieldOut.value;
                }
                port 'Beacon beams in' : ~BeamBundlePort {
                    in item :>> fields = 'FF Beacon FF Turbulence Pass'.fieldIn.value;
                }
                port 'Affected beacons out' : BeamBundlePort {
                    out item :>> fields = 'FF Beacon NF Turbulence Pass'.fieldOut.value;
                }
                part 'NF Turbulence' : TurbulenceRegion {
                    :>> regionIdentifier = "NF";
                }
                part 'FF Turbulence' : TurbulenceRegion {
                    :>> regionIdentifier = "FF";
                }
                part 'Primary NF Turbulence Pass' : FresnelFFTPropagation;
                part 'Primary NF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                part 'Primary FF Turbulence Pass' : FresnelFFTPropagation {
                    :>> planeName = "Primary Beam Score Plane";
                }
                part 'Primary FF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                part 'FF Beacon FF Turbulence Pass' : FresnelFFTPropagation;
                part 'FF Beacon FF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                part 'FF Beacon NF Turbulence Pass' : FresnelFFTPropagation;
                part 'FF Beacon NF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                connection 'Primary beam to turbulence' connect 'Primary beam to turbulence in' to 'Primary NF Turbulence Pass'.fieldIn;
                connection 'Primary beam to turbulence 2' connect 'Primary NF Turbulence Pass'.fieldOut to 'Primary FF Turbulence Pass'.fieldIn;
                connection 'Primary beam return from turbulence' connect 'Primary FF Turbulence Pass'.fieldOut to 'Primary beam return from turbulence out';
                connection 'FF beacon to turbulence' connect 'FF beacon to turbulence in' to 'FF Beacon FF Turbulence Pass'.fieldIn;
                connection 'FF beacon to turbulence 2' connect 'FF Beacon FF Turbulence Pass'.fieldOut to 'FF Beacon NF Turbulence Pass'.fieldIn;
                connection 'FF return to correction' connect 'FF Beacon NF Turbulence Pass'.fieldOut to 'FF return to correction out';
            }
            part 'Beacon Sources' : BeaconOptics {
                port 'FF beacon to turbulence out' : FieldPort {
                    doc /* ff_optical_out; delegates existing FF beacon to turbulence; no new optical computation. */
                }
                port 'Beacon beams out' : BeamBundlePort {
                    out item :>> fields = 'FF BIL'.fieldOut.value;
                }
                part 'FF BIL' : GaussianLaserSource {
                    :>> wavelength = 1070;
                }
                connection 'FF beacon to turbulence' connect 'FF BIL'.fieldOut to 'FF beacon to turbulence out';
            }
            part 'Wavefront Sensing and Control' : WavefrontSensingAndControl {
                port 'FF return to sensing in' : ~FieldPort {
                    doc /* ff_optical_in; delegates existing FF return to sensing; no new optical computation. */
                }
                port 'FF Detector Calibration in' : ~CalibrationPort {
                    doc /* ff_calibration_in; delegates existing FF Detector Calibration; no new optical computation. */
                }
                port 'FF WFS Calibration in' : ~CalibrationPort {
                    doc /* ff_calibration_in; delegates existing FF WFS Calibration; no new optical computation. */
                }
                port 'FF Reconstructor Calibration in' : ~CalibrationPort {
                    doc /* ff_calibration_in; delegates existing FF Reconstructor Calibration; no new optical computation. */
                }
                port 'FF DM Response Calibration in' : ~CalibrationPort {
                    doc /* ff_calibration_in; delegates existing FF DM Response Calibration; no new optical computation. */
                }
                port 'FF DM commands out' : CommandPort {
                    doc /* ff_command_out; delegates existing FF DM commands; no new optical computation. */
                }
                port 'Corrected beacons in' : ~BeamBundlePort {
                    in item :>> fields = 'FF Sensing Station'.'FF Lenslet Array'.fieldIn.value;
                }
                port 'Mirror commands out' : CommandBundlePort {
                    out item :>> commands = 'FF Sensing Station'.'FF Controller'.commandsOut.value;
                }
                part 'FF Sensing Station' : WfsStationAssembly {
                    port 'FF return to sensing in' : ~FieldPort {
                        doc /* ff_optical_in; delegates existing FF return to sensing; no new optical computation. */
                    }
                    port 'FF Detector Calibration in' : ~CalibrationPort {
                        doc /* ff_calibration_in; delegates existing FF Detector Calibration; no new optical computation. */
                    }
                    port 'FF WFS Calibration in' : ~CalibrationPort {
                        doc /* ff_calibration_in; delegates existing FF WFS Calibration; no new optical computation. */
                    }
                    port 'FF Reconstructor Calibration in' : ~CalibrationPort {
                        doc /* ff_calibration_in; delegates existing FF Reconstructor Calibration; no new optical computation. */
                    }
                    port 'FF DM Response Calibration in' : ~CalibrationPort {
                        doc /* ff_calibration_in; delegates existing FF DM Response Calibration; no new optical computation. */
                    }
                    port 'FF DM commands out' : CommandPort {
                        doc /* ff_command_out; delegates existing FF DM commands; no new optical computation. */
                    }
                    part 'FF Lenslet Geometry' : LensletGeometry;
                    part 'FF Lenslet Array' : LensletArray;
                    part 'FF Lenslet Focal Propagation' : FresnelFFTPropagation;
                    part 'FF Detector' : DetectorCore;
                    part 'FF WFS Camera' : PhysicalCamera;
                    part 'FF WFS' : ShackHartmannWfs {
                        :>> referencePlane = "FF WFS Pupil";
                        :>> calibration = "scao-FF-WFS-calibration-pending";
                    }
                    part 'FF Reconstructor' : WeightedLeastSquaresReconstructor {
                        :>> referencePlane = "FF WFS Pupil";
                        :>> calibration = "scao-FF-WFS-calibration-pending";
                        :>> reconstructionIdentity = "scao-FF-reconstructor-calibration-pending";
                    }
                    part 'FF Command Mapper' : LinearCommandMapper {
                        :>> mirrors = "Single DM Unit";
                        :>> sizes = 16;
                        :>> planes = "FF WFS Pupil";
                        :>> calibrations = "scao-FF-WFS-calibration-pending";
                        :>> reconstructionIdentities = "scao-FF-reconstructor-calibration-pending";
                    }
                    part 'FF Controller' : IntegralMirrorController;
                    connection 'FF return to sensing' connect 'FF return to sensing in' to 'FF Lenslet Array'.fieldIn;
                    connection 'FF return to sensing 2' connect 'FF Lenslet Array'.fieldOut to 'FF Lenslet Focal Propagation'.fieldIn;
                    connection 'FF Detector Calibration binding' connect 'FF Detector Calibration in' to 'FF Detector'.calibrationIn;
                    connection 'FF return to sensing 3' connect 'FF Lenslet Focal Propagation'.fieldOut to 'FF WFS Camera'.fieldIn;
                    connection 'FF beacon camera' connect 'FF WFS Camera'.cameraOut to 'FF WFS'.cameraIn;
                    connection 'FF WFS Calibration binding' connect 'FF WFS Calibration in' to 'FF WFS'.calibrationIn;
                    connection 'FF beacon measurement' connect 'FF WFS'.slopesOut to 'FF Reconstructor'.slopesIn;
                    connection 'FF Reconstructor Calibration binding' connect 'FF Reconstructor Calibration in' to 'FF Reconstructor'.calibrationIn;
                    connection 'FF beacon estimate' connect 'FF Reconstructor'.estimateOut to 'FF Command Mapper'.estimateIn;
                    connection 'FF DM Response Calibration binding' connect 'FF DM Response Calibration in' to 'FF Command Mapper'.calibrationIn;
                    connection 'FF beacon correction' connect 'FF Command Mapper'.correctionOut to 'FF Controller'.correctionIn;
                    connection 'FF DM commands' connect 'FF Controller'.commandsOut to 'FF DM commands out';
                }
                connection 'FF return to sensing' connect 'FF return to sensing in' to 'FF Sensing Station'.'FF return to sensing in';
                connection 'FF Detector Calibration binding' connect 'FF Detector Calibration in' to 'FF Sensing Station'.'FF Detector Calibration in';
                connection 'FF WFS Calibration binding' connect 'FF WFS Calibration in' to 'FF Sensing Station'.'FF WFS Calibration in';
                connection 'FF Reconstructor Calibration binding' connect 'FF Reconstructor Calibration in' to 'FF Sensing Station'.'FF Reconstructor Calibration in';
                connection 'FF DM Response Calibration binding' connect 'FF DM Response Calibration in' to 'FF Sensing Station'.'FF DM Response Calibration in';
                connection 'FF DM commands' connect 'FF Sensing Station'.'FF DM commands out' to 'FF DM commands out';
            }
            part 'Beacon Scoring' : EvaluationAssembly {
                port 'Corrected FF return in' : ~FieldPort {
                    doc /* ff_optical_in; delegates existing Corrected FF return; no new optical computation. */
                }
                port 'FF Beacon Score metrics out' : MetricsPort {
                    doc /* ff_metrics_out; delegates existing FF Beacon Score metrics; no new optical computation. */
                }
                port 'Corrected beacons in' : ~BeamBundlePort {
                    in item :>> fields = 'FF Beacon Score'.fieldIn.value;
                }
                part 'FF Beacon Score' : NativeFieldMetrics;
                connection 'Corrected FF return' connect 'Corrected FF return in' to 'FF Beacon Score'.fieldIn;
                connection 'FF Beacon Score metrics' connect 'FF Beacon Score'.metricsOut to 'FF Beacon Score metrics out';
            }
            part 'Simulation Support' : SimulationSupport {
                port 'Primary Scoring metrics in' : ~MetricsPort {
                    doc /* primary_metrics_in; delegates existing Primary Scoring metrics; no new optical computation. */
                }
                port 'FF Beacon Score metrics in' : ~MetricsPort {
                    doc /* ff_metrics_in; delegates existing FF Beacon Score metrics; no new optical computation. */
                }
                part 'Optical FFT' : FftSolverCufft;
                part 'Wavefront Modes' : ZernikeWavefrontBasis {
                    :>> degree = 4;
                    :>> radius_m = 6.0E-4;
                }
                part 'Mirror Influence Basis' : GaussianInfluenceBasis {
                    :>> columns = 4;
                    :>> rows = 4;
                    :>> pitch_m = 2.666666666666667E-4;
                    :>> sigma_m = 2.3333333333333333E-4;
                }
                part 'Primary Beam Score Pinned Reference' : PinnedNominalFieldSource {
                    :>> filename = AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'.'Simulation Assets'.'Primary Beam Score Clear-Path Reference'.uri;
                    :>> planeName = "Primary Beam Score Plane";
                }
                part 'Primary Beam Score Recorder' : FieldMetricsWriter {
                    :>> filename = "scao-primary_score.csv";
                }
                part 'FF Beacon Score Pinned Reference' : PinnedNominalFieldSource {
                    :>> filename = AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'.'Simulation Assets'.'FF Beacon Score Clear-Path Reference'.uri;
                    :>> planeName = "FF Beacon Score Plane";
                }
                part 'FF Beacon Score Recorder' : FieldMetricsWriter {
                    :>> filename = "scao-FF_score.csv";
                }
                part 'FF Measurement Audit' : SHMeasurementAudit;
                part 'FF Pinned Nominal Field' : PinnedNominalFieldSource {
                    :>> filename = AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'.'Simulation Assets'.'FF Nominal Pupil Reference'.uri;
                    :>> planeName = "FF WFS Pupil";
                }
                part 'FF Wavefront Audit' : WavefrontExposureAudit {
                    :>> truthPlane = "FF WFS Pupil";
                    :>> nominalPlane = "FF WFS Pupil";
                    :>> measurementPlane = "FF WFS Pupil";
                    :>> nominalIdentity = "scao-FF-nominal-pupil-pending";
                }
                part 'FF Error Recorder' : ExposureAuditWriter {
                    :>> filename = "scao-ff-errors.csv";
                }
                connection 'Primary Scoring metrics' connect 'Primary Scoring metrics in' to 'Primary Beam Score Recorder'.metricsIn;
                connection 'FF Beacon Score metrics' connect 'FF Beacon Score metrics in' to 'FF Beacon Score Recorder'.metricsIn;
            }
            part 'Simulation Assets' : SimulationAssetCollection {
                port 'FF Detector Calibration out' : CalibrationPort {
                    doc /* ff_calibration_out; delegates existing FF Detector Calibration; no new optical computation. */
                }
                port 'FF WFS Calibration out' : CalibrationPort {
                    doc /* ff_calibration_out; delegates existing FF WFS Calibration; no new optical computation. */
                }
                port 'FF Reconstructor Calibration out' : CalibrationPort {
                    doc /* ff_calibration_out; delegates existing FF Reconstructor Calibration; no new optical computation. */
                }
                port 'FF DM Response Calibration out' : CalibrationPort {
                    doc /* ff_calibration_out; delegates existing FF DM Response Calibration; no new optical computation. */
                }
                part 'Layout Manifest' : LayoutManifest {
                    :>> uri = "layouts/scao/layout.json";
                    :>> version = "1.0.0";
                    :>> status = "draft";
                    :>> schemaVersion = "glue-layout-v1";
                    :>> layoutIdentifier = "scao";
                    :>> calibrationFiles = ('Simulation Assets'.'FF Detector Calibration', 'Simulation Assets'.'FF WFS Calibration',
                                            'Simulation Assets'.'FF Reconstructor Calibration', 'Simulation Assets'.'FF DM Response Calibration');

                    :>> nominalFields = ('Simulation Assets'.'Primary Beam Score Clear-Path Reference', 'Simulation Assets'.'FF Beacon Score Clear-Path Reference',
                                         'Simulation Assets'.'FF Nominal Pupil Reference');
                }
                part 'Glue XML Template' : GlueXmlTemplate {
                    :>> uri = "layouts/scao/template.xml";
                    :>> version = "pending";
                    :>> status = "unresolved";
                    :>> layoutIdentifier = "scao";
                }
                part 'Primary Beam Score Clear-Path Reference' : NominalFieldResource {
                    :>> referencePlane = "Primary Beam Score Plane";
                    :>> calibrationIdentifier = "scao-primary_score-clear-reference-pending";
                    :>> validOpticalConfiguration = "SCAO Testbed";
                    :>> uri = "layouts/scao/nominal/primary-beam-score.bin";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF Beacon Score Clear-Path Reference' : NominalFieldResource {
                    :>> referencePlane = "FF Beacon Score Plane";
                    :>> calibrationIdentifier = "scao-FF_score-clear-reference-pending";
                    :>> validOpticalConfiguration = "SCAO Testbed";
                    :>> uri = "layouts/scao/nominal/ff-beacon-score.bin";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF Detector Calibration' : DetectorCalibrationResource {
                    :>> unitIdentifier = "FF-WFS-unit";
                    :>> calibrationIdentifier = "scao-FF-detector-calibration-pending";
                    :>> validOpticalConfiguration = "SCAO Testbed";
                    :>> nativeInputNames = ("pixelPitch_m", "qe", "fullWell_e", "readNoise_e", "darkCurrent_e_s", "nativeAdcBits", "prnuSigma", "dsnuSigma_e",
                                            "adcBiasAdu", "diffusionSigmaPx", "columnFpnSigma", "ambientIrradiance", "fluoroFreq_Hz", "fluoroModAmp", "fluoroPhase_rad");

                    :>> uri = "layouts/scao/calibrations/ff-detector.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF WFS Calibration' : WfsCalibrationResource {
                    :>> unitIdentifier = "FF-WFS-unit";
                    :>> calibrationIdentifier = "scao-FF-WFS-calibration-pending";
                    :>> validOpticalConfiguration = "SCAO Testbed";
                    :>> nativeInputNames = ("referencePlane", "calibration", "biasAdu", "backgroundAdu", "electronsPerAdu", "readNoiseElectrons", "minimumFluxAdu",
                                            "varianceFloor", "maximumLinearAdu", "referenceX_m", "referenceY_m", "enabledSubapertures");

                    :>> uri = "layouts/scao/calibrations/ff-wfs.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF Reconstructor Calibration' : ReconstructorCalibrationResource {
                    :>> unitIdentifier = "FF-WFS-unit";
                    :>> calibrationIdentifier = "scao-FF-reconstructor-calibration-pending";
                    :>> validOpticalConfiguration = "SCAO Testbed";
                    :>> nativeInputNames = ("referencePlane", "calibration", "reconstructionIdentity", "regularization", "processingLatency_s", "maxPending",
                    "response");

                    :>> uri = "layouts/scao/calibrations/ff-reconstructor.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF DM Response Calibration' : ControlCalibrationResource {
                    :>> unitIdentifier = "Single DM Unit";
                    :>> calibrationIdentifier = "scao-FF-DM-response-pending";
                    :>> validOpticalConfiguration = "SCAO Testbed";
                    :>> nativeInputNames = ("planes", "basisIdentities", "calibrations", "reconstructionIdentities", "mirrors", "mirrorBasisIdentities", "sizes",
                                            "response", "reference_m", "variances_m2", "objectivePupilDiameters_m", "objectiveCenterX_m", "objectiveCenterY_m",
                                            "objectivePlaneWeights", "objectiveSamplesAcross", "requireFullAuthority", "regularization", "maxSkew_s", "maxAge_s");

                    :>> uri = "layouts/scao/calibrations/ff-dm-response.json";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                part 'FF Nominal Pupil Reference' : NominalFieldResource {
                    :>> referencePlane = "FF WFS Pupil";
                    :>> unitIdentifier = "FF-WFS-unit";
                    :>> calibrationIdentifier = "scao-FF-nominal-pupil-pending";
                    :>> validOpticalConfiguration = "SCAO Testbed";
                    :>> uri = "layouts/scao/nominal/ff-wfs-pupil.bin";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
                connection 'FF Detector Calibration binding' connect 'FF Detector Calibration'.calibrationOut to 'FF Detector Calibration out';
                connection 'FF WFS Calibration binding' connect 'FF WFS Calibration'.calibrationOut to 'FF WFS Calibration out';
                connection 'FF Reconstructor Calibration binding' connect 'FF Reconstructor Calibration'.calibrationOut to 'FF Reconstructor Calibration out';
                connection 'FF DM Response Calibration binding' connect 'FF DM Response Calibration'.calibrationOut to 'FF DM Response Calibration out';
            }
            bind layoutManifest = 'Simulation Assets'.'Layout Manifest';
            bind xmlTemplate = 'Simulation Assets'.'Glue XML Template';
            assert constraint {
                size(Turbulence.'Primary NF Turbulence Pass Phase Views') == size(Turbulence.'NF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'Primary NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'NF Turbulence'.layers#(i)
                }
            }
            assert constraint {
                (1..size(Turbulence.'Primary NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ?
                            Turbulence.'NF Turbulence'.layerPositions_m#(1) else Turbulence.'NF Turbulence'.layerPositions_m#(i) -
                                    Turbulence.'NF Turbulence'.layerPositions_m#(i - 1))
                }
            }
            assert constraint {
                size(Turbulence.'Primary FF Turbulence Pass Phase Views') == size(Turbulence.'FF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'Primary FF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary FF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'FF Turbulence'.layers#(i)
                }
            }
            assert constraint {
                (1..size(Turbulence.'Primary FF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary FF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ?
                            Turbulence.'FF Turbulence'.layerPositions_m#(1) else Turbulence.'FF Turbulence'.layerPositions_m#(i) -
                                    Turbulence.'FF Turbulence'.layerPositions_m#(i - 1))
                }
            }
            assert constraint {
                size(Turbulence.'FF Beacon FF Turbulence Pass Phase Views') == size(Turbulence.'FF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'FF Beacon FF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'FF Beacon FF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'FF Turbulence'.layers#(size(Turbulence.'FF Turbulence'.layers) -
                            i + 1)
                }
            }
            assert constraint {
                (1..size(Turbulence.'FF Beacon FF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'FF Beacon FF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ? Turbulence.'FF Turbulence'.length_m -
                            Turbulence.'FF Turbulence'.layerPositions_m#(size(Turbulence.'FF Turbulence'.layers)) else
                                    Turbulence.'FF Turbulence'.layerPositions_m#(size(Turbulence.'FF Turbulence'.layers) - i + 2) -
                                            Turbulence.'FF Turbulence'.layerPositions_m#(size(Turbulence.'FF Turbulence'.layers) - i + 1))
                }
            }
            assert constraint {
                size(Turbulence.'FF Beacon NF Turbulence Pass Phase Views') == size(Turbulence.'NF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'FF Beacon NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'FF Beacon NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'NF Turbulence'.layers#(size(Turbulence.'NF Turbulence'.layers) -
                            i + 1)
                }
            }
            assert constraint {
                (1..size(Turbulence.'FF Beacon NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'FF Beacon NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ? Turbulence.'NF Turbulence'.length_m -
                            Turbulence.'NF Turbulence'.layerPositions_m#(size(Turbulence.'NF Turbulence'.layers)) else
                                    Turbulence.'NF Turbulence'.layerPositions_m#(size(Turbulence.'NF Turbulence'.layers) - i + 2) -
                                            Turbulence.'NF Turbulence'.layerPositions_m#(size(Turbulence.'NF Turbulence'.layers) - i + 1))
                }
            }
            bind 'Simulation Assets'.'Layout Manifest'.xmlTemplate = 'Simulation Assets'.'Glue XML Template';
            bind Turbulence.'NF Turbulence'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'FF Turbulence'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'Single DM Unit'.basis = 'Simulation Support'.'Mirror Influence Basis';
            bind 'Primary Source'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Pass through Single DM'.inputField = 'Primary Source';
            bind 'Corrective Optics'.'Primary Correction Train'.'Primary Pass through Single DM'.surface = 'Corrective Optics'.'Single DM Unit';
            bind Turbulence.'Primary NF Turbulence Pass'.inputField = 'Corrective Optics'.'Primary Correction Train'.'Primary Pass through Single DM';
            bind Turbulence.'Primary NF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'Primary NF Turbulence Pass'.dz = Turbulence.'NF Turbulence'.length_m;
            bind Turbulence.'Primary NF Turbulence Pass'.phasePerturbations = Turbulence.'Primary NF Turbulence Pass Phase Views';
            bind Turbulence.'Primary FF Turbulence Pass'.inputField = Turbulence.'Primary NF Turbulence Pass';
            bind Turbulence.'Primary FF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'Primary FF Turbulence Pass'.dz = Turbulence.'FF Turbulence'.length_m;
            bind Turbulence.'Primary FF Turbulence Pass'.phasePerturbations = Turbulence.'Primary FF Turbulence Pass Phase Views';
            bind 'Primary Scoring'.inputField = Turbulence.'Primary FF Turbulence Pass';
            bind 'Simulation Support'.'Primary Beam Score Pinned Reference'.nominalData = 'Simulation Assets'.'Primary Beam Score Clear-Path Reference';
            bind 'Primary Scoring'.referenceField = 'Simulation Support'.'Primary Beam Score Pinned Reference';
            bind 'Simulation Support'.'Primary Beam Score Recorder'.metrics = 'Primary Scoring';
            bind 'Beacon Sources'.'FF BIL'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'FF Beacon FF Turbulence Pass'.inputField = 'Beacon Sources'.'FF BIL';
            bind Turbulence.'FF Beacon FF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'FF Beacon FF Turbulence Pass'.dz = Turbulence.'FF Turbulence'.length_m;
            bind Turbulence.'FF Beacon FF Turbulence Pass'.phasePerturbations = Turbulence.'FF Beacon FF Turbulence Pass Phase Views';
            bind Turbulence.'FF Beacon NF Turbulence Pass'.inputField = Turbulence.'FF Beacon FF Turbulence Pass';
            bind Turbulence.'FF Beacon NF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'FF Beacon NF Turbulence Pass'.dz = Turbulence.'NF Turbulence'.length_m;
            bind Turbulence.'FF Beacon NF Turbulence Pass'.phasePerturbations = Turbulence.'FF Beacon NF Turbulence Pass Phase Views';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Pass through Single DM'.inputField = Turbulence.'FF Beacon NF Turbulence Pass';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Return Pass through Single DM'.surface = 'Corrective Optics'.'Single DM Unit';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Receiver Splitter'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF Return Pass through Single DM';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Port'.splitter = 'Corrective Optics'.'FF Return Correction Train'.'FF Receiver Splitter';
            bind 'Corrective Optics'.'FF Return Correction Train'.'FF Score Port'.splitter = 'Corrective Optics'.'FF Return Correction Train'.'FF Receiver Splitter';
            bind 'Beacon Scoring'.'FF Beacon Score'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF Score Port';
            bind 'Simulation Support'.'FF Beacon Score Pinned Reference'.nominalData = 'Simulation Assets'.'FF Beacon Score Clear-Path Reference';
            bind 'Beacon Scoring'.'FF Beacon Score'.referenceField = 'Simulation Support'.'FF Beacon Score Pinned Reference';
            bind 'Simulation Support'.'FF Beacon Score Recorder'.metrics = 'Beacon Scoring'.'FF Beacon Score';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Array'.inputField = 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Port';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Array'.geometry = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Geometry';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Focal Propagation'.inputField = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Array';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Focal Propagation'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Simulation Assets'.'FF Detector Calibration'.targetModel = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Detector';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS Camera'.propagation = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Focal Propagation';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS Camera'.detectorCore = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Detector';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS'.camera = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS Camera';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS'.geometry = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Lenslet Geometry';
            bind 'Simulation Assets'.'FF WFS Calibration'.targetModel = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Reconstructor'.sensor = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Reconstructor'.basis = 'Simulation Support'.'Wavefront Modes';
            bind 'Simulation Assets'.'FF Reconstructor Calibration'.targetModel = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Reconstructor';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Command Mapper'.estimators = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Reconstructor';
            bind 'Simulation Assets'.'FF DM Response Calibration'.targetModel = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Command Mapper';
            bind 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Controller'.mapper = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Command Mapper';
            bind 'Corrective Optics'.'Single DM Unit'.commands = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Controller';
            bind 'Simulation Support'.'FF Measurement Audit'.sensor = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS';
            bind 'Simulation Support'.'FF Measurement Audit'.camera = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS Camera';
            bind 'Simulation Support'.'FF Pinned Nominal Field'.nominalData = 'Simulation Assets'.'FF Nominal Pupil Reference';
            bind 'Simulation Support'.'FF Wavefront Audit'.truthField = 'Corrective Optics'.'FF Return Correction Train'.'FF WFS Port';
            bind 'Simulation Support'.'FF Wavefront Audit'.nominalField = 'Simulation Support'.'FF Pinned Nominal Field';
            bind 'Simulation Support'.'FF Wavefront Audit'.camera = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS Camera';
            bind 'Simulation Support'.'FF Wavefront Audit'.reconstructor = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF Reconstructor';
            bind 'Simulation Support'.'FF Wavefront Audit'.sensor = 'Wavefront Sensing and Control'.'FF Sensing Station'.'FF WFS';
            bind 'Simulation Support'.'FF Wavefront Audit'.basis = 'Simulation Support'.'Wavefront Modes';
            bind 'Simulation Support'.'FF Error Recorder'.measurementAudit = 'Simulation Support'.'FF Measurement Audit';
            bind 'Simulation Support'.'FF Error Recorder'.wavefrontAudit = 'Simulation Support'.'FF Wavefront Audit';
            connection 'Detail Primary beam to correction' connect 'Primary Source'.fieldOut to 'Corrective Optics'.'Primary beam to correction in';
            connection 'Detail Primary beam to turbulence' connect 'Corrective Optics'.'Primary beam to turbulence out' to Turbulence.'Primary beam to turbulence in';
            connection 'Detail Primary beam return from turbulence' connect Turbulence.'Primary beam return from turbulence out' to 'Primary Scoring'.fieldIn;
            connection 'Detail Primary Scoring metrics' connect 'Primary Scoring'.metricsOut to 'Simulation Support'.'Primary Scoring metrics in';
            connection 'Detail FF beacon to turbulence' connect 'Beacon Sources'.'FF beacon to turbulence out' to Turbulence.'FF beacon to turbulence in';
            connection 'Detail FF return to correction' connect Turbulence.'FF return to correction out' to 'Corrective Optics'.'FF return to correction in';
            connection 'Detail Corrected FF return' connect 'Corrective Optics'.'Corrected FF return out' to 'Beacon Scoring'.'Corrected FF return in';
            connection 'Detail FF Beacon Score metrics' connect 'Beacon Scoring'.'FF Beacon Score metrics out' to 'Simulation Support'.'FF Beacon Score metrics in';
            connection 'Detail FF return to sensing' connect 'Corrective Optics'.'FF return to sensing out' to 'Wavefront Sensing and Control'.'FF return to sensing in';
            connection 'Detail FF Detector Calibration binding'
                    connect 'Simulation Assets'.'FF Detector Calibration out'
                    to 'Wavefront Sensing and Control'.'FF Detector Calibration in';

            connection 'Detail FF WFS Calibration binding'
                    connect 'Simulation Assets'.'FF WFS Calibration out'
                    to 'Wavefront Sensing and Control'.'FF WFS Calibration in';

            connection 'Detail FF Reconstructor Calibration binding'
                    connect 'Simulation Assets'.'FF Reconstructor Calibration out'
                    to 'Wavefront Sensing and Control'.'FF Reconstructor Calibration in';

            connection 'Detail FF DM Response Calibration binding'
                    connect 'Simulation Assets'.'FF DM Response Calibration out'
                    to 'Wavefront Sensing and Control'.'FF DM Response Calibration in';

            connection 'Detail FF DM commands' connect 'Wavefront Sensing and Control'.'FF DM commands out' to 'Corrective Optics'.'FF DM commands in';
            interface 'primary beam' : ScalarFieldLink connect 'Primary Source'.fieldOut to 'Corrective Optics'.'Primary beam in';
            interface 'conditioned beam' : ScalarFieldLink connect 'Corrective Optics'.'Primary beam out' to Turbulence.'Primary beam in';
            interface 'affected beam' : ScalarFieldLink connect Turbulence.'Primary beam out' to 'Primary Scoring'.fieldIn;
            interface 'beacon beams' : BeamBundleLink connect 'Beacon Sources'.'Beacon beams out' to Turbulence.'Beacon beams in';
            interface 'affected beacons' : BeamBundleLink connect Turbulence.'Affected beacons out' to 'Corrective Optics'.'Affected beacons in';
            interface 'beacons to WFS' : BeamBundleLink
                    connect 'Corrective Optics'.'Corrected beacons to sensing'
                    to 'Wavefront Sensing and Control'.'Corrected beacons in';

            interface commands : CommandBundleLink connect 'Wavefront Sensing and Control'.'Mirror commands out' to 'Corrective Optics'.'Mirror commands in';
            interface 'beacons after correction' : BeamBundleLink connect 'Corrective Optics'.'Corrected beacons to scoring' to 'Beacon Scoring'.'Corrected beacons in';
            bind 'Simulation Support'.'Primary Beam Score Pinned Reference'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Simulation Support'.'FF Beacon Score Pinned Reference'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Simulation Support'.'FF Pinned Nominal Field'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind studyDefinition = AdaptiveOpticsStudy::Studies::'Pilot Study';
        }
        part 'Uncorrected Testbed' : OpticalBench {
            doc /* Beam-path configuration: original leaf identities, native values, optical ordering, control and sharing are preserved. Eight typed summary interfaces collect exact existing scalar optical/command publications; independent beam fields are not mixed. Detailed connections remain below the overview. Numerical geometry/calibration remains unqualified. */
            :>> correctionMode = "uncorrected";
            :>> idealChannelIsolation = true;
            :>> geometryStatus = "Approved component architecture; calibration and numerical qualification tracked separately";
            :>> scenarioContract = "Environmental scenario and realization seeds are shared across layouts independently of layout, view, template, and calibration identity";
            part 'Primary Source' : GaussianLaserSource {
                :>> wavelength = 1070;
            }
            part 'Primary Scoring' : NativeFieldMetrics;
            part Turbulence : TurbulenceEnvironment {
                port 'Primary beam to turbulence in' : ~FieldPort {
                    doc /* primary_optical_in; delegates existing Primary beam to turbulence; no new optical computation. */
                }
                port 'Primary beam return from turbulence out' : FieldPort {
                    doc /* primary_optical_out; delegates existing Primary beam return from turbulence; no new optical computation. */
                }
                port 'Primary beam in' : ~FieldPort {
                    in item :>> value = 'Primary NF Turbulence Pass'.fieldIn.value;
                }
                port 'Primary beam out' : FieldPort {
                    out item :>> value = 'Primary FF Turbulence Pass'.fieldOut.value;
                }
                part 'NF Turbulence' : TurbulenceRegion {
                    :>> regionIdentifier = "NF";
                }
                part 'FF Turbulence' : TurbulenceRegion {
                    :>> regionIdentifier = "FF";
                }
                part 'Primary NF Turbulence Pass' : FresnelFFTPropagation;
                part 'Primary NF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                part 'Primary FF Turbulence Pass' : FresnelFFTPropagation {
                    :>> planeName = "Primary Beam Score Plane";
                }
                part 'Primary FF Turbulence Pass Phase Views' : PhaseScreenView [1..*] ordered;
                connection 'Primary beam to turbulence' connect 'Primary beam to turbulence in' to 'Primary NF Turbulence Pass'.fieldIn;
                connection 'Primary beam to turbulence 2' connect 'Primary NF Turbulence Pass'.fieldOut to 'Primary FF Turbulence Pass'.fieldIn;
                connection 'Primary beam return from turbulence' connect 'Primary FF Turbulence Pass'.fieldOut to 'Primary beam return from turbulence out';
            }
            part 'Simulation Support' : SimulationSupport {
                port 'Primary Scoring metrics in' : ~MetricsPort {
                    doc /* primary_metrics_in; delegates existing Primary Scoring metrics; no new optical computation. */
                }
                part 'Optical FFT' : FftSolverCufft;
                part 'Primary Beam Score Pinned Reference' : PinnedNominalFieldSource {
                    :>> filename = AdaptiveOpticsStudy::'Optics Layouts'::'Uncorrected Testbed'.'Simulation Assets'.'Primary Beam Score Clear-Path Reference'.uri;
                    :>> planeName = "Primary Beam Score Plane";
                }
                part 'Primary Beam Score Recorder' : FieldMetricsWriter {
                    :>> filename = "uncorrected-primary_score.csv";
                }
                connection 'Primary Scoring metrics' connect 'Primary Scoring metrics in' to 'Primary Beam Score Recorder'.metricsIn;
            }
            part 'Simulation Assets' : SimulationAssetCollection {
                part 'Layout Manifest' : LayoutManifest {
                    :>> uri = "layouts/uncorrected/layout.json";
                    :>> version = "1.0.0";
                    :>> status = "draft";
                    :>> schemaVersion = "glue-layout-v1";
                    :>> layoutIdentifier = "uncorrected";
                    :>> nominalFields = 'Simulation Assets'.'Primary Beam Score Clear-Path Reference';
                }
                part 'Glue XML Template' : GlueXmlTemplate {
                    :>> uri = "layouts/uncorrected/template.xml";
                    :>> version = "pending";
                    :>> status = "unresolved";
                    :>> layoutIdentifier = "uncorrected";
                }
                part 'Primary Beam Score Clear-Path Reference' : NominalFieldResource {
                    :>> referencePlane = "Primary Beam Score Plane";
                    :>> calibrationIdentifier = "uncorrected-primary_score-clear-reference-pending";
                    :>> validOpticalConfiguration = "Uncorrected Testbed";
                    :>> uri = "layouts/uncorrected/nominal/primary-beam-score.bin";
                    :>> version = "pending";
                    :>> status = "unresolved";
                }
            }
            bind layoutManifest = 'Simulation Assets'.'Layout Manifest';
            bind xmlTemplate = 'Simulation Assets'.'Glue XML Template';
            assert constraint {
                size(Turbulence.'Primary NF Turbulence Pass Phase Views') == size(Turbulence.'NF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'Primary NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'NF Turbulence'.layers#(i)
                }
            }
            assert constraint {
                (1..size(Turbulence.'Primary NF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary NF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ?
                            Turbulence.'NF Turbulence'.layerPositions_m#(1) else Turbulence.'NF Turbulence'.layerPositions_m#(i) -
                                    Turbulence.'NF Turbulence'.layerPositions_m#(i - 1))
                }
            }
            assert constraint {
                size(Turbulence.'Primary FF Turbulence Pass Phase Views') == size(Turbulence.'FF Turbulence'.layers)
            }
            assert constraint {
                (1..size(Turbulence.'Primary FF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary FF Turbulence Pass Phase Views'#(i) as PhaseScreenView).realization === Turbulence.'FF Turbulence'.layers#(i)
                }
            }
            assert constraint {
                (1..size(Turbulence.'Primary FF Turbulence Pass Phase Views'))->forAll {
                    in i;
                    (Turbulence.'Primary FF Turbulence Pass Phase Views'#(i) as PhaseScreenView).layerDz == (if i == 1 ?
                            Turbulence.'FF Turbulence'.layerPositions_m#(1) else Turbulence.'FF Turbulence'.layerPositions_m#(i) -
                                    Turbulence.'FF Turbulence'.layerPositions_m#(i - 1))
                }
            }
            bind 'Simulation Assets'.'Layout Manifest'.xmlTemplate = 'Simulation Assets'.'Glue XML Template';
            bind Turbulence.'NF Turbulence'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'FF Turbulence'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind 'Primary Source'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'Primary NF Turbulence Pass'.inputField = 'Primary Source';
            bind Turbulence.'Primary NF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'Primary NF Turbulence Pass'.dz = Turbulence.'NF Turbulence'.length_m;
            bind Turbulence.'Primary NF Turbulence Pass'.phasePerturbations = Turbulence.'Primary NF Turbulence Pass Phase Views';
            bind Turbulence.'Primary FF Turbulence Pass'.inputField = Turbulence.'Primary NF Turbulence Pass';
            bind Turbulence.'Primary FF Turbulence Pass'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind Turbulence.'Primary FF Turbulence Pass'.dz = Turbulence.'FF Turbulence'.length_m;
            bind Turbulence.'Primary FF Turbulence Pass'.phasePerturbations = Turbulence.'Primary FF Turbulence Pass Phase Views';
            bind 'Primary Scoring'.inputField = Turbulence.'Primary FF Turbulence Pass';
            bind 'Simulation Support'.'Primary Beam Score Pinned Reference'.nominalData = 'Simulation Assets'.'Primary Beam Score Clear-Path Reference';
            bind 'Primary Scoring'.referenceField = 'Simulation Support'.'Primary Beam Score Pinned Reference';
            bind 'Simulation Support'.'Primary Beam Score Recorder'.metrics = 'Primary Scoring';
            connection 'Detail Primary beam to turbulence' connect 'Primary Source'.fieldOut to Turbulence.'Primary beam to turbulence in';
            connection 'Detail Primary beam return from turbulence' connect Turbulence.'Primary beam return from turbulence out' to 'Primary Scoring'.fieldIn;
            connection 'Detail Primary Scoring metrics' connect 'Primary Scoring'.metricsOut to 'Simulation Support'.'Primary Scoring metrics in';
            interface 'primary beam' : ScalarFieldLink connect 'Primary Source'.fieldOut to Turbulence.'Primary beam in';
            interface 'affected beam' : ScalarFieldLink connect Turbulence.'Primary beam out' to 'Primary Scoring'.fieldIn;
            bind 'Simulation Support'.'Primary Beam Score Pinned Reference'.fftSolver = 'Simulation Support'.'Optical FFT';
            bind studyDefinition = AdaptiveOpticsStudy::Studies::'Pilot Study';
        }
        view 'MCAO Overview' : DS_Views::SymbolicViews::iv {
            doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
            expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::*;
            filter KerML::Root::Element::declaredName == "Corrective Optics" or KerML::Root::Element::declaredName == "Turbulence" or
                    KerML::Root::Element::declaredName == "Beacon Sources" or KerML::Root::Element::declaredName == "Wavefront Sensing and Control" or
                            KerML::Root::Element::declaredName == "Beacon Scoring" or KerML::Root::Element::declaredName == "Primary Source" or
                                    KerML::Root::Element::declaredName == "Primary Scoring" or KerML::Root::Element::declaredName == "primary beam" or
                                            KerML::Root::Element::declaredName == "conditioned beam" or KerML::Root::Element::declaredName == "affected beam" or
                                                    KerML::Root::Element::declaredName == "beacon beams" or KerML::Root::Element::declaredName == "affected beacons" or
                                                            KerML::Root::Element::declaredName == "beacons to WFS" or KerML::Root::Element::declaredName == "commands" or
                                                                    KerML::Root::Element::declaredName == "beacons after correction";
        }
        package 'MCAO Details' {
            view 'Corrective Optics' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::'Corrective Optics'::*;
                filter KerML::Root::Element::declaredName == "Primary Correction Train" or KerML::Root::Element::declaredName == "NF Return Correction Train" or
                        KerML::Root::Element::declaredName == "FF Return Correction Train" or KerML::Root::Element::declaredName == "NF DM Unit" or
                                KerML::Root::Element::declaredName == "FF DM Unit" or KerML::Root::Element::declaredName == "Primary beam to correction" or
                                        KerML::Root::Element::declaredName == "FF DM Unit surface" or KerML::Root::Element::declaredName == "NF DM Unit surface" or
                                                KerML::Root::Element::declaredName == "Primary beam to turbulence" or
                                                        KerML::Root::Element::declaredName == "NF return to correction" or
                                                                KerML::Root::Element::declaredName == "NF DM Unit surface 2" or
                                                                        KerML::Root::Element::declaredName == "Corrected NF return" or
                                                                                KerML::Root::Element::declaredName == "NF return to sensing" or
                                                                                        KerML::Root::Element::declaredName == "NF DM commands" or
                                                                                                KerML::Root::Element::declaredName == "FF return to correction" or
                                                                                                        KerML::Root::Element::declaredName == "NF DM Unit surface 3" or
                                                                                                                KerML::Root::Element::declaredName == "FF DM Unit surface 2" or
                                                                                                                        KerML::Root::Element::declaredName == "Corrected FF return" or
                                                                                                                                KerML::Root::Element::declaredName == "FF return to sensing" or
                                                                                                                                        KerML::Root::Element::declaredName == "FF DM commands";
            }
            view Turbulence : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::Turbulence::*;
                filter KerML::Root::Element::declaredName == "NF Turbulence" or KerML::Root::Element::declaredName == "FF Turbulence" or
                        KerML::Root::Element::declaredName == "Primary NF Turbulence Pass" or
                                KerML::Root::Element::declaredName == "Primary NF Turbulence Pass Phase Views" or
                                        KerML::Root::Element::declaredName == "Primary FF Turbulence Pass" or
                                                KerML::Root::Element::declaredName == "Primary FF Turbulence Pass Phase Views" or
                                                        KerML::Root::Element::declaredName == "NF Beacon NF Turbulence Pass" or
                                                                KerML::Root::Element::declaredName == "NF Beacon NF Turbulence Pass Phase Views" or
                                                                        KerML::Root::Element::declaredName == "FF Beacon FF Turbulence Pass" or
                                                                                KerML::Root::Element::declaredName == "FF Beacon FF Turbulence Pass Phase Views" or
                                                                                        KerML::Root::Element::declaredName == "FF Beacon NF Turbulence Pass" or
                                                                                                KerML::Root::Element::declaredName == "FF Beacon NF Turbulence Pass Phase Views" or
                                                                                                        KerML::Root::Element::declaredName == "Primary beam to turbulence" or
                                                                                                                KerML::Root::Element::declaredName == "Primary beam to turbulence 2" or
                                                                                                                        KerML::Root::Element::declaredName == "Primary beam return from turbulence" or
                                                                                                                                KerML::Root::Element::declaredName == "NF beacon to turbulence" or
                                                                                                                                        KerML::Root::Element::declaredName == "NF return to correction" or
                                                                                                                                                KerML::Root::Element::declaredName == "FF beacon to turbulence" or
                                                                                                                                                        KerML::Root::Element::declaredName == "FF beacon to turbulence 2" or
                                                                                                                                                                KerML::Root::Element::declaredName == "FF return to correction";
            }
            view 'Beacon Sources' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::'Beacon Sources'::*;
                filter KerML::Root::Element::declaredName == "NF BIL" or KerML::Root::Element::declaredName == "FF BIL" or
                        KerML::Root::Element::declaredName == "NF beacon to turbulence" or KerML::Root::Element::declaredName == "FF beacon to turbulence";
            }
            view 'Wavefront Sensing and Control' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::'Wavefront Sensing and Control'::*;
                filter KerML::Root::Element::declaredName == "NF Sensing Station" or KerML::Root::Element::declaredName == "FF Sensing Station" or
                        KerML::Root::Element::declaredName == "NF return to sensing" or KerML::Root::Element::declaredName == "NF Detector Calibration binding" or
                                KerML::Root::Element::declaredName == "NF WFS Calibration binding" or
                                        KerML::Root::Element::declaredName == "NF Reconstructor Calibration binding" or
                                                KerML::Root::Element::declaredName == "NF DM Response Calibration binding" or
                                                        KerML::Root::Element::declaredName == "NF DM commands" or
                                                                KerML::Root::Element::declaredName == "FF return to sensing" or
                                                                        KerML::Root::Element::declaredName == "FF Detector Calibration binding" or
                                                                                KerML::Root::Element::declaredName == "FF WFS Calibration binding" or
                                                                                        KerML::Root::Element::declaredName == "FF Reconstructor Calibration binding" or
                                                                                                KerML::Root::Element::declaredName == "FF DM Response Calibration binding" or
                                                                                                        KerML::Root::Element::declaredName == "FF DM commands";
            }
            view 'Beacon Scoring' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::'Beacon Scoring'::*;
                filter KerML::Root::Element::declaredName == "NF Beacon Score" or KerML::Root::Element::declaredName == "FF Beacon Score" or
                        KerML::Root::Element::declaredName == "Corrected NF return" or KerML::Root::Element::declaredName == "NF Beacon Score metrics" or
                                KerML::Root::Element::declaredName == "Corrected FF return" or KerML::Root::Element::declaredName == "FF Beacon Score metrics";
            }
            view 'Primary Correction Train' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::'Corrective Optics'::'Primary Correction Train'::*;
                filter KerML::Root::Element::declaredName == "Primary Source Conditioner" or KerML::Root::Element::declaredName == "Primary Pass through FF DM" or
                        KerML::Root::Element::declaredName == "Primary Relay Input" or KerML::Root::Element::declaredName == "Primary Conjugate Relay Lens" or
                                KerML::Root::Element::declaredName == "Primary Relay Output" or KerML::Root::Element::declaredName == "Primary Pass through NF DM" or
                                        KerML::Root::Element::declaredName == "Primary Launch Lens" or
                                                KerML::Root::Element::declaredName == "Primary beam to correction" or
                                                        KerML::Root::Element::declaredName == "Primary beam to correction 2" or
                                                                KerML::Root::Element::declaredName == "FF DM Unit surface" or
                                                                        KerML::Root::Element::declaredName == "Primary beam to correction 3" or
                                                                                KerML::Root::Element::declaredName == "Primary beam to correction 4" or
                                                                                        KerML::Root::Element::declaredName == "Primary beam to correction 5" or
                                                                                                KerML::Root::Element::declaredName == "Primary beam to correction 6" or
                                                                                                        KerML::Root::Element::declaredName == "NF DM Unit surface" or
                                                                                                                KerML::Root::Element::declaredName == "Primary beam to correction 7" or
                                                                                                                        KerML::Root::Element::declaredName == "Primary beam to turbulence" or
                                                                                                                                KerML::Root::Element::declaredName == "Primary Propagation to Launch Lens" or
                                                                                                                                        KerML::Root::Element::declaredName == "Primary beam to launch lens";
            }
            view 'NF Return Correction Train' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::'Corrective Optics'::'NF Return Correction Train'::*;
                filter KerML::Root::Element::declaredName == "NF Return Launch Lens" or KerML::Root::Element::declaredName == "NF Return to Aperture DM" or
                        KerML::Root::Element::declaredName == "NF Return Pass through NF DM" or KerML::Root::Element::declaredName == "NF WFS Relay Input" or
                                KerML::Root::Element::declaredName == "NF WFS Relay Lens A" or KerML::Root::Element::declaredName == "NF WFS Relay Middle" or
                                        KerML::Root::Element::declaredName == "NF WFS Relay Lens B" or KerML::Root::Element::declaredName == "NF WFS Relay Output" or
                                                KerML::Root::Element::declaredName == "NF WFS Pupil Collimator" or
                                                        KerML::Root::Element::declaredName == "NF Receiver Splitter" or
                                                                KerML::Root::Element::declaredName == "NF WFS Port" or
                                                                        KerML::Root::Element::declaredName == "NF Score Port" or
                                                                                KerML::Root::Element::declaredName == "NF return to correction" or
                                                                                        KerML::Root::Element::declaredName == "NF return to correction 2" or
                                                                                                KerML::Root::Element::declaredName == "NF return to correction 3" or
                                                                                                        KerML::Root::Element::declaredName == "NF DM Unit surface" or
                                                                                                                KerML::Root::Element::declaredName == "NF return to correction 4" or
                                                                                                                        KerML::Root::Element::declaredName == "NF return to correction 5" or
                                                                                                                                KerML::Root::Element::declaredName == "NF return to correction 6" or
                                                                                                                                        KerML::Root::Element::declaredName == "NF return to correction 7" or
                                                                                                                                                KerML::Root::Element::declaredName == "NF return to correction 8" or
                                                                                                                                                        KerML::Root::Element::declaredName == "NF return to correction 9" or
                                                                                                                                                                KerML::Root::Element::declaredName == "NF return to correction 10" or
                                                                                                                                                                        KerML::Root::Element::declaredName == "NF return to correction 11" or
                                                                                                                                                                                KerML::Root::Element::declaredName == "NF return to correction 12" or
                                                                                                                                                                                        KerML::Root::Element::declaredName == "Corrected NF return" or
                                                                                                                                                                                                KerML::Root::Element::declaredName == "NF return to sensing";
            }
            view 'NF Sensing Station' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::'Wavefront Sensing and Control'::'NF Sensing Station'::*;
                filter KerML::Root::Element::declaredName == "NF Lenslet Geometry" or KerML::Root::Element::declaredName == "NF Lenslet Array" or
                        KerML::Root::Element::declaredName == "NF Lenslet Focal Propagation" or KerML::Root::Element::declaredName == "NF Detector" or
                                KerML::Root::Element::declaredName == "NF WFS Camera" or KerML::Root::Element::declaredName == "NF WFS" or
                                        KerML::Root::Element::declaredName == "NF Reconstructor" or KerML::Root::Element::declaredName == "NF Command Mapper" or
                                                KerML::Root::Element::declaredName == "NF Controller" or KerML::Root::Element::declaredName == "NF return to sensing" or
                                                        KerML::Root::Element::declaredName == "NF return to sensing 2" or
                                                                KerML::Root::Element::declaredName == "NF Detector Calibration binding" or
                                                                        KerML::Root::Element::declaredName == "NF return to sensing 3" or
                                                                                KerML::Root::Element::declaredName == "NF beacon camera" or
                                                                                        KerML::Root::Element::declaredName == "NF WFS Calibration binding" or
                                                                                                KerML::Root::Element::declaredName == "NF beacon measurement" or
                                                                                                        KerML::Root::Element::declaredName == "NF Reconstructor Calibration binding" or
                                                                                                                KerML::Root::Element::declaredName == "NF beacon estimate" or
                                                                                                                        KerML::Root::Element::declaredName == "NF DM Response Calibration binding" or
                                                                                                                                KerML::Root::Element::declaredName == "NF beacon correction" or
                                                                                                                                        KerML::Root::Element::declaredName == "NF DM commands";
            }
            view 'FF Return Correction Train' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::'Corrective Optics'::'FF Return Correction Train'::*;
                filter KerML::Root::Element::declaredName == "FF Return Launch Lens" or KerML::Root::Element::declaredName == "FF Return to Aperture DM" or
                        KerML::Root::Element::declaredName == "FF Return Pass through NF DM" or KerML::Root::Element::declaredName == "FF Return Relay Input" or
                                KerML::Root::Element::declaredName == "FF Return Conjugate Relay Lens" or
                                        KerML::Root::Element::declaredName == "FF Return Relay Output" or
                                                KerML::Root::Element::declaredName == "FF Return Pass through FF DM" or
                                                        KerML::Root::Element::declaredName == "FF WFS Relay Input" or
                                                                KerML::Root::Element::declaredName == "FF WFS Relay Lens A" or
                                                                        KerML::Root::Element::declaredName == "FF WFS Relay Middle" or
                                                                                KerML::Root::Element::declaredName == "FF WFS Relay Lens B" or
                                                                                        KerML::Root::Element::declaredName == "FF WFS Relay Output" or
                                                                                                KerML::Root::Element::declaredName == "FF WFS Pupil Collimator" or
                                                                                                        KerML::Root::Element::declaredName == "FF Receiver Splitter" or
                                                                                                                KerML::Root::Element::declaredName == "FF WFS Port" or
                                                                                                                        KerML::Root::Element::declaredName == "FF Score Port" or
                                                                                                                                KerML::Root::Element::declaredName == "FF return to correction" or
                                                                                                                                        KerML::Root::Element::declaredName == "FF return to correction 2" or
                                                                                                                                                KerML::Root::Element::declaredName == "FF return to correction 3" or
                                                                                                                                                        KerML::Root::Element::declaredName == "NF DM Unit surface" or
                                                                                                                                                                KerML::Root::Element::declaredName == "FF return to correction 4" or
                                                                                                                                                                        KerML::Root::Element::declaredName == "FF return to correction 5" or
                                                                                                                                                                                KerML::Root::Element::declaredName == "FF return to correction 6" or
                                                                                                                                                                                        KerML::Root::Element::declaredName == "FF return to correction 7" or
                                                                                                                                                                                                KerML::Root::Element::declaredName == "FF DM Unit surface" or
                                                                                                                                                                                                        KerML::Root::Element::declaredName == "FF return to correction 8" or
                                                                                                                                                                                                                KerML::Root::Element::declaredName == "FF return to correction 9" or
                                                                                                                                                                                                                        KerML::Root::Element::declaredName == "FF return to correction 10" or
                                                                                                                                                                                                                                KerML::Root::Element::declaredName == "FF return to correction 11" or
                                                                                                                                                                                                                                        KerML::Root::Element::declaredName == "FF return to correction 12" or
                                                                                                                                                                                                                                                KerML::Root::Element::declaredName == "FF return to correction 13" or
                                                                                                                                                                                                                                                        KerML::Root::Element::declaredName == "FF return to correction 14" or
                                                                                                                                                                                                                                                                KerML::Root::Element::declaredName == "FF return to correction 15" or
                                                                                                                                                                                                                                                                        KerML::Root::Element::declaredName == "FF return to correction 16" or
                                                                                                                                                                                                                                                                                KerML::Root::Element::declaredName == "Corrected FF return" or
                                                                                                                                                                                                                                                                                        KerML::Root::Element::declaredName == "FF return to sensing";
            }
            view 'FF Sensing Station' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'::'Wavefront Sensing and Control'::'FF Sensing Station'::*;
                filter KerML::Root::Element::declaredName == "FF Lenslet Geometry" or KerML::Root::Element::declaredName == "FF Lenslet Array" or
                        KerML::Root::Element::declaredName == "FF Lenslet Focal Propagation" or KerML::Root::Element::declaredName == "FF Detector" or
                                KerML::Root::Element::declaredName == "FF WFS Camera" or KerML::Root::Element::declaredName == "FF WFS" or
                                        KerML::Root::Element::declaredName == "FF Reconstructor" or KerML::Root::Element::declaredName == "FF Command Mapper" or
                                                KerML::Root::Element::declaredName == "FF Controller" or KerML::Root::Element::declaredName == "FF return to sensing" or
                                                        KerML::Root::Element::declaredName == "FF return to sensing 2" or
                                                                KerML::Root::Element::declaredName == "FF Detector Calibration binding" or
                                                                        KerML::Root::Element::declaredName == "FF return to sensing 3" or
                                                                                KerML::Root::Element::declaredName == "FF beacon camera" or
                                                                                        KerML::Root::Element::declaredName == "FF WFS Calibration binding" or
                                                                                                KerML::Root::Element::declaredName == "FF beacon measurement" or
                                                                                                        KerML::Root::Element::declaredName == "FF Reconstructor Calibration binding" or
                                                                                                                KerML::Root::Element::declaredName == "FF beacon estimate" or
                                                                                                                        KerML::Root::Element::declaredName == "FF DM Response Calibration binding" or
                                                                                                                                KerML::Root::Element::declaredName == "FF beacon correction" or
                                                                                                                                        KerML::Root::Element::declaredName == "FF DM commands";
            }
        }
        view 'SCAO Overview' : DS_Views::SymbolicViews::iv {
            doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
            expose AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'::*;
            filter KerML::Root::Element::declaredName == "Corrective Optics" or KerML::Root::Element::declaredName == "Turbulence" or
                    KerML::Root::Element::declaredName == "Beacon Sources" or KerML::Root::Element::declaredName == "Wavefront Sensing and Control" or
                            KerML::Root::Element::declaredName == "Beacon Scoring" or KerML::Root::Element::declaredName == "Primary Source" or
                                    KerML::Root::Element::declaredName == "Primary Scoring" or KerML::Root::Element::declaredName == "primary beam" or
                                            KerML::Root::Element::declaredName == "conditioned beam" or KerML::Root::Element::declaredName == "affected beam" or
                                                    KerML::Root::Element::declaredName == "beacon beams" or KerML::Root::Element::declaredName == "affected beacons" or
                                                            KerML::Root::Element::declaredName == "beacons to WFS" or KerML::Root::Element::declaredName == "commands" or
                                                                    KerML::Root::Element::declaredName == "beacons after correction";
        }
        package 'SCAO Details' {
            view 'Corrective Optics' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'::'Corrective Optics'::*;
                filter KerML::Root::Element::declaredName == "Primary Correction Train" or KerML::Root::Element::declaredName == "FF Return Correction Train" or
                        KerML::Root::Element::declaredName == "Single DM Unit" or KerML::Root::Element::declaredName == "Primary beam to correction" or
                                KerML::Root::Element::declaredName == "Single DM Unit surface" or KerML::Root::Element::declaredName == "Primary beam to turbulence" or
                                        KerML::Root::Element::declaredName == "FF return to correction" or
                                                KerML::Root::Element::declaredName == "Single DM Unit surface 2" or
                                                        KerML::Root::Element::declaredName == "Corrected FF return" or
                                                                KerML::Root::Element::declaredName == "FF return to sensing" or
                                                                        KerML::Root::Element::declaredName == "FF DM commands";
            }
            view Turbulence : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'::Turbulence::*;
                filter KerML::Root::Element::declaredName == "NF Turbulence" or KerML::Root::Element::declaredName == "FF Turbulence" or
                        KerML::Root::Element::declaredName == "Primary NF Turbulence Pass" or
                                KerML::Root::Element::declaredName == "Primary NF Turbulence Pass Phase Views" or
                                        KerML::Root::Element::declaredName == "Primary FF Turbulence Pass" or
                                                KerML::Root::Element::declaredName == "Primary FF Turbulence Pass Phase Views" or
                                                        KerML::Root::Element::declaredName == "FF Beacon FF Turbulence Pass" or
                                                                KerML::Root::Element::declaredName == "FF Beacon FF Turbulence Pass Phase Views" or
                                                                        KerML::Root::Element::declaredName == "FF Beacon NF Turbulence Pass" or
                                                                                KerML::Root::Element::declaredName == "FF Beacon NF Turbulence Pass Phase Views" or
                                                                                        KerML::Root::Element::declaredName == "Primary beam to turbulence" or
                                                                                                KerML::Root::Element::declaredName == "Primary beam to turbulence 2" or
                                                                                                        KerML::Root::Element::declaredName == "Primary beam return from turbulence" or
                                                                                                                KerML::Root::Element::declaredName == "FF beacon to turbulence" or
                                                                                                                        KerML::Root::Element::declaredName == "FF beacon to turbulence 2" or
                                                                                                                                KerML::Root::Element::declaredName == "FF return to correction";
            }
            view 'Beacon Sources' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'::'Beacon Sources'::*;
                filter KerML::Root::Element::declaredName == "FF BIL" or KerML::Root::Element::declaredName == "FF beacon to turbulence";
            }
            view 'Wavefront Sensing and Control' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'::'Wavefront Sensing and Control'::*;
                filter KerML::Root::Element::declaredName == "FF Sensing Station" or KerML::Root::Element::declaredName == "FF return to sensing" or
                        KerML::Root::Element::declaredName == "FF Detector Calibration binding" or KerML::Root::Element::declaredName == "FF WFS Calibration binding" or
                                KerML::Root::Element::declaredName == "FF Reconstructor Calibration binding" or
                                        KerML::Root::Element::declaredName == "FF DM Response Calibration binding" or
                                                KerML::Root::Element::declaredName == "FF DM commands";
            }
            view 'Beacon Scoring' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'::'Beacon Scoring'::*;
                filter KerML::Root::Element::declaredName == "FF Beacon Score" or KerML::Root::Element::declaredName == "Corrected FF return" or
                        KerML::Root::Element::declaredName == "FF Beacon Score metrics";
            }
            view 'Primary Correction Train' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'::'Corrective Optics'::'Primary Correction Train'::*;
                filter KerML::Root::Element::declaredName == "Primary Pass through Single DM" or KerML::Root::Element::declaredName == "Primary beam to correction" or
                        KerML::Root::Element::declaredName == "Single DM Unit surface" or KerML::Root::Element::declaredName == "Primary beam to turbulence";
            }
            view 'FF Return Correction Train' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'::'Corrective Optics'::'FF Return Correction Train'::*;
                filter KerML::Root::Element::declaredName == "FF Return Pass through Single DM" or KerML::Root::Element::declaredName == "FF Receiver Splitter" or
                        KerML::Root::Element::declaredName == "FF WFS Port" or KerML::Root::Element::declaredName == "FF Score Port" or
                                KerML::Root::Element::declaredName == "FF return to correction" or KerML::Root::Element::declaredName == "Single DM Unit surface" or
                                        KerML::Root::Element::declaredName == "FF return to correction 2" or
                                                KerML::Root::Element::declaredName == "FF return to correction 3" or
                                                        KerML::Root::Element::declaredName == "FF return to correction 4" or
                                                                KerML::Root::Element::declaredName == "Corrected FF return" or
                                                                        KerML::Root::Element::declaredName == "FF return to sensing";
            }
            view 'FF Sensing Station' : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'::'Wavefront Sensing and Control'::'FF Sensing Station'::*;
                filter KerML::Root::Element::declaredName == "FF Lenslet Geometry" or KerML::Root::Element::declaredName == "FF Lenslet Array" or
                        KerML::Root::Element::declaredName == "FF Lenslet Focal Propagation" or KerML::Root::Element::declaredName == "FF Detector" or
                                KerML::Root::Element::declaredName == "FF WFS Camera" or KerML::Root::Element::declaredName == "FF WFS" or
                                        KerML::Root::Element::declaredName == "FF Reconstructor" or KerML::Root::Element::declaredName == "FF Command Mapper" or
                                                KerML::Root::Element::declaredName == "FF Controller" or KerML::Root::Element::declaredName == "FF return to sensing" or
                                                        KerML::Root::Element::declaredName == "FF return to sensing 2" or
                                                                KerML::Root::Element::declaredName == "FF Detector Calibration binding" or
                                                                        KerML::Root::Element::declaredName == "FF return to sensing 3" or
                                                                                KerML::Root::Element::declaredName == "FF beacon camera" or
                                                                                        KerML::Root::Element::declaredName == "FF WFS Calibration binding" or
                                                                                                KerML::Root::Element::declaredName == "FF beacon measurement" or
                                                                                                        KerML::Root::Element::declaredName == "FF Reconstructor Calibration binding" or
                                                                                                                KerML::Root::Element::declaredName == "FF beacon estimate" or
                                                                                                                        KerML::Root::Element::declaredName == "FF DM Response Calibration binding" or
                                                                                                                                KerML::Root::Element::declaredName == "FF beacon correction" or
                                                                                                                                        KerML::Root::Element::declaredName == "FF DM commands";
            }
        }
        view 'UNCORRECTED Overview' : DS_Views::SymbolicViews::iv {
            doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
            expose AdaptiveOpticsStudy::'Optics Layouts'::'Uncorrected Testbed'::*;
            filter KerML::Root::Element::declaredName == "Turbulence" or KerML::Root::Element::declaredName == "Primary Source" or
                    KerML::Root::Element::declaredName == "Primary Scoring" or KerML::Root::Element::declaredName == "primary beam" or
                            KerML::Root::Element::declaredName == "affected beam";
        }
        package 'UNCORRECTED Details' {
            view Turbulence : DS_Views::SymbolicViews::iv {
                doc /* Expose only immediate namespace members selected by this exact name filter: child part symbols and level-local named connections. Display Exposed Elements uses the selected non-root connections as paths. Do not use the unrestricted Display Connectors command, which traverses contained-component relationships. No parent part, helper binding or deeper member is selected. */
                expose AdaptiveOpticsStudy::'Optics Layouts'::'Uncorrected Testbed'::Turbulence::*;
                filter KerML::Root::Element::declaredName == "NF Turbulence" or KerML::Root::Element::declaredName == "FF Turbulence" or
                        KerML::Root::Element::declaredName == "Primary NF Turbulence Pass" or
                                KerML::Root::Element::declaredName == "Primary NF Turbulence Pass Phase Views" or
                                        KerML::Root::Element::declaredName == "Primary FF Turbulence Pass" or
                                                KerML::Root::Element::declaredName == "Primary FF Turbulence Pass Phase Views" or
                                                        KerML::Root::Element::declaredName == "Primary beam to turbulence" or
                                                                KerML::Root::Element::declaredName == "Primary beam to turbulence 2" or
                                                                        KerML::Root::Element::declaredName == "Primary beam return from turbulence";
            }
        }
    }
    package Studies {
        private import AdaptiveOpticsStudy::'Simulation Assets'::*;
        part 'Pilot Study' : StudyDefinitionFile {
            doc /* Editable study intent associated with all three layouts. Numeric bounds and the chosen method live in study.json and are validated by the generic bridge. Fixed hardware and environmental realization identities remain separate from presentation. No study or asset hash is embedded here, avoiding circular source hashes. */
            :>> uri = "study.json";
            :>> version = "1.0.0";
            :>> status = "design; resolved and pinned when the run package is built";
            :>> schemaVersion = "glue-study-v1";
            :>> samplingBackend = "external Glue campaign bridge";
            :>> layouts = (AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'.'Simulation Assets'.'Layout Manifest',
                           AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'.'Simulation Assets'.'Layout Manifest',
                           AdaptiveOpticsStudy::'Optics Layouts'::'Uncorrected Testbed'.'Simulation Assets'.'Layout Manifest');
        }
    }
    package Configurations {
        package MCAO {
            part AdaptiveOpticsStudy : GlueCore::Executor[1] {
                :>> enableOutput = true;
                :>> threaded = false;
                :>> clevel = "WARN";
                :>> flevel = "INFO";
                :>> seed = 136785556;
                part Bench : GlueCore::System[1] {
                    :>> rate = 500.000;
                    :>> tstart = 0.00000;
                    :>> tstop = 2.04400;
                    part ConfiguredBench : ConfigurationAssembly[1] {
                        doc /* Transparent configuration grouping: the native object order
                           and names remain those of the pinned flat System. Design layout:
                           AdaptiveOpticsStudy::'Optics Layouts'::'MCAO Testbed'. */
                        part Compute : FftSolverFftw[1] {
                        }
                        part Modes : ZernikeWavefrontBasis[1] {
                            :>> degree = 4;
                            :>> radius_m = 0.000600000;
                        }
                        part Influences : GaussianInfluenceBasis[1] {
                            :>> columns = 4;
                            :>> rows = 4;
                            :>> pitch_m = 0.000266667;
                            :>> sigma_m = 0.000233333;
                        }
                        part NFReceiverSplit : BeamSplitter[1] {
                            :>> transmission = 0.800000;
                            :>> reflection = 0.200000;
                            :>> inputField = NFPupil;
                        }
                        part NFLenslets : LensletGeometry[1] {
                            :>> columns = 5;
                            :>> rows = 5;
                            :>> pitchX_m = 0.000240000;
                            :>> pitchY_m = 0.000240000;
                            :>> focalLength_m = 0.00600000;
                            :>> fillFactor = 1.00000;
                        }
                        part NFDetector : DetectorCore[1] {
                            :>> seed = 1808337325;
                            :>> independentFixedPatternSeed = true;
                            :>> fixedPatternSeed = 902;
                            :>> qe = 0.500000;
                            :>> fullWell_e = 1.00000e+07;
                            :>> readNoise_e = 1.00000;
                            :>> darkCurrent_e_s = 0.00000;
                            :>> nativeAdcBits = 16;
                            :>> prnuSigma = 0.0200000;
                            :>> dsnuSigma_e = 1.00000;
                            :>> adcBiasAdu = 100.000;
                            :>> diffusionSigmaPx = 0.600000;
                            :>> columnFpnSigma = 0.0100000;
                        }
                        part FFReceiverSplit : BeamSplitter[1] {
                            :>> transmission = 0.800000;
                            :>> reflection = 0.200000;
                            :>> inputField = FFPupil;
                        }
                        part FFLenslets : LensletGeometry[1] {
                            :>> columns = 5;
                            :>> rows = 5;
                            :>> pitchX_m = 0.000240000;
                            :>> pitchY_m = 0.000240000;
                            :>> focalLength_m = 0.00600000;
                            :>> fillFactor = 1.00000;
                        }
                        part FFDetector : DetectorCore[1] {
                            :>> seed = 3800573;
                            :>> independentFixedPatternSeed = true;
                            :>> fixedPatternSeed = 901;
                            :>> qe = 0.500000;
                            :>> fullWell_e = 1.00000e+07;
                            :>> readNoise_e = 1.00000;
                            :>> darkCurrent_e_s = 0.00000;
                            :>> nativeAdcBits = 16;
                            :>> prnuSigma = 0.0200000;
                            :>> dsnuSigma_e = 1.00000;
                            :>> adcBiasAdu = 100.000;
                            :>> diffusionSigmaPx = 0.600000;
                            :>> columnFpnSigma = 0.0100000;
                        }
                        part PrimaryNominal : PinnedNominalFieldSource[1] {
                            :>> order = 1;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 1;
                            :>> planeName = "PrimaryScoringPlane";
                            :>> filename = "nominal/primary-beam-score.bin";
                            :>> fftSolver = Compute;
                        }
                        part NFNominalPupil : PinnedNominalFieldSource[1] {
                            :>> order = 1;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 1;
                            :>> planeName = "NFPupil";
                            :>> filename = "nominal/nf-wfs-pupil.bin";
                            :>> fftSolver = Compute;
                        }
                        part NFNominalBeacon : PinnedNominalFieldSource[1] {
                            :>> order = 1;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 1;
                            :>> planeName = "NFBeaconScore";
                            :>> filename = "nominal/nf-beacon-score.bin";
                            :>> fftSolver = Compute;
                        }
                        part FFNominalPupil : PinnedNominalFieldSource[1] {
                            :>> order = 1;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 1;
                            :>> planeName = "FFPupil";
                            :>> filename = "nominal/ff-wfs-pupil.bin";
                            :>> fftSolver = Compute;
                        }
                        part FFNominalBeacon : PinnedNominalFieldSource[1] {
                            :>> order = 1;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 1;
                            :>> planeName = "FFBeaconScore";
                            :>> filename = "nominal/ff-beacon-score.bin";
                            :>> fftSolver = Compute;
                        }
                        part PrimarySource : GaussianLaserSource[1] {
                            :>> order = 2;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 2;
                            :>> gridColumns = 1280;
                            :>> gridRows = 1280;
                            :>> gridColumnLength = 4.00000e-06;
                            :>> gridRowLength = 4.00000e-06;
                            :>> pupilCenterColumn = 639.500;
                            :>> pupilCenterRow = 639.500;
                            :>> wavelength = 1070.00;
                            :>> waistRadius = 0.000500000;
                            :>> initPower = 1.00000e-06;
                            :>> fftSolver = Compute;
                        }
                        part NFSource : GaussianLaserSource[1] {
                            :>> order = 2;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 2;
                            :>> gridColumns = 1280;
                            :>> gridRows = 1280;
                            :>> gridColumnLength = 4.00000e-06;
                            :>> gridRowLength = 4.00000e-06;
                            :>> pupilCenterColumn = 639.500;
                            :>> pupilCenterRow = 639.500;
                            :>> wavelength = 1070.00;
                            :>> waistRadius = 5.00000e-05;
                            :>> initPower = 2.32500e-07;
                            :>> fftSolver = Compute;
                        }
                        part FFSource : GaussianLaserSource[1] {
                            :>> order = 2;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 2;
                            :>> gridColumns = 1280;
                            :>> gridRows = 1280;
                            :>> gridColumnLength = 4.00000e-06;
                            :>> gridRowLength = 4.00000e-06;
                            :>> pupilCenterColumn = 639.500;
                            :>> pupilCenterRow = 639.500;
                            :>> wavelength = 1070.00;
                            :>> waistRadius = 5.00000e-05;
                            :>> initPower = 2.32500e-07;
                            :>> fftSolver = Compute;
                        }
                        part Medium0 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.507597;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1377683369;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium1 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.286253;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 444096818;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium2 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.167097;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 2065555363;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium3 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.100966;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1797996419;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium4 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0631496;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1308002606;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium5 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0408838;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 2036395303;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium6 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0273980;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1029702643;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium7 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0190053;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1742318228;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium8 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0136463;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 886578335;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium9 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0101424;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1809344153;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium10 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00780285;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1825852606;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium11 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00621371;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 771391373;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium12 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00512194;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 702799443;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium13 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00437022;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 399344819;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium14 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00385973;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 748456251;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium15 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00352854;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1988320603;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium16 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00333902;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 2045845448;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium17 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00327061;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 372076351;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium18 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00331606;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 299410577;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium19 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00348018;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 472033709;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium20 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00378064;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 800965039;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium21 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00425123;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1962628281;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium22 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00494822;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1793335693;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium23 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00596168;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1185965689;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium24 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00743488;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1772016065;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium25 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00959764;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1981597103;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium26 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0128245;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1107415750;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium27 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0177379;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 627317189;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium28 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0253952;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 750172397;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium29 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0376345;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1171269086;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium30 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0577308;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1481459771;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium31 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0916677;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1158668804;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part PrimaryNFView0 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00235983;
                            :>> realization = Medium0;
                        }
                        part PrimaryNFView1 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404384;
                            :>> realization = Medium1;
                        }
                        part PrimaryNFView2 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404374;
                            :>> realization = Medium2;
                        }
                        part PrimaryNFView3 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404365;
                            :>> realization = Medium3;
                        }
                        part PrimaryNFView4 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404356;
                            :>> realization = Medium4;
                        }
                        part PrimaryNFView5 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404348;
                            :>> realization = Medium5;
                        }
                        part PrimaryNFView6 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404340;
                            :>> realization = Medium6;
                        }
                        part PrimaryNFView7 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404333;
                            :>> realization = Medium7;
                        }
                        part PrimaryNFView8 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404327;
                            :>> realization = Medium8;
                        }
                        part PrimaryNFView9 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404321;
                            :>> realization = Medium9;
                        }
                        part PrimaryNFView10 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404316;
                            :>> realization = Medium10;
                        }
                        part PrimaryNFView11 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404312;
                            :>> realization = Medium11;
                        }
                        part PrimaryNFView12 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404308;
                            :>> realization = Medium12;
                        }
                        part PrimaryNFView13 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium13;
                        }
                        part PrimaryNFView14 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404302;
                            :>> realization = Medium14;
                        }
                        part PrimaryNFView15 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404300;
                            :>> realization = Medium15;
                        }
                        part PrimaryFFView16 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00205273;
                            :>> realization = Medium16;
                        }
                        part PrimaryFFView17 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium17;
                        }
                        part PrimaryFFView18 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium18;
                        }
                        part PrimaryFFView19 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium19;
                        }
                        part PrimaryFFView20 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404299;
                            :>> realization = Medium20;
                        }
                        part PrimaryFFView21 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404301;
                            :>> realization = Medium21;
                        }
                        part PrimaryFFView22 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium22;
                        }
                        part PrimaryFFView23 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404307;
                            :>> realization = Medium23;
                        }
                        part PrimaryFFView24 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404311;
                            :>> realization = Medium24;
                        }
                        part PrimaryFFView25 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404315;
                            :>> realization = Medium25;
                        }
                        part PrimaryFFView26 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404320;
                            :>> realization = Medium26;
                        }
                        part PrimaryFFView27 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404326;
                            :>> realization = Medium27;
                        }
                        part PrimaryFFView28 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404332;
                            :>> realization = Medium28;
                        }
                        part PrimaryFFView29 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404339;
                            :>> realization = Medium29;
                        }
                        part PrimaryFFView30 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404346;
                            :>> realization = Medium30;
                        }
                        part PrimaryFFView31 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404355;
                            :>> realization = Medium31;
                        }
                        part NFNFView15 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00199026;
                            :>> realization = Medium15;
                        }
                        part NFNFView14 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404300;
                            :>> realization = Medium14;
                        }
                        part NFNFView13 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404302;
                            :>> realization = Medium13;
                        }
                        part NFNFView12 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium12;
                        }
                        part NFNFView11 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404308;
                            :>> realization = Medium11;
                        }
                        part NFNFView10 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404312;
                            :>> realization = Medium10;
                        }
                        part NFNFView9 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404316;
                            :>> realization = Medium9;
                        }
                        part NFNFView8 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404321;
                            :>> realization = Medium8;
                        }
                        part NFNFView7 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404327;
                            :>> realization = Medium7;
                        }
                        part NFNFView6 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404333;
                            :>> realization = Medium6;
                        }
                        part NFNFView5 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404340;
                            :>> realization = Medium5;
                        }
                        part NFNFView4 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404348;
                            :>> realization = Medium4;
                        }
                        part NFNFView3 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404356;
                            :>> realization = Medium3;
                        }
                        part NFNFView2 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404365;
                            :>> realization = Medium2;
                        }
                        part NFNFView1 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404374;
                            :>> realization = Medium1;
                        }
                        part NFNFView0 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404384;
                            :>> realization = Medium0;
                        }
                        part FFFFView31 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00229978;
                            :>> realization = Medium31;
                        }
                        part FFFFView30 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404355;
                            :>> realization = Medium30;
                        }
                        part FFFFView29 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404346;
                            :>> realization = Medium29;
                        }
                        part FFFFView28 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404339;
                            :>> realization = Medium28;
                        }
                        part FFFFView27 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404332;
                            :>> realization = Medium27;
                        }
                        part FFFFView26 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404326;
                            :>> realization = Medium26;
                        }
                        part FFFFView25 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404320;
                            :>> realization = Medium25;
                        }
                        part FFFFView24 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404315;
                            :>> realization = Medium24;
                        }
                        part FFFFView23 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404311;
                            :>> realization = Medium23;
                        }
                        part FFFFView22 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404307;
                            :>> realization = Medium22;
                        }
                        part FFFFView21 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium21;
                        }
                        part FFFFView20 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404301;
                            :>> realization = Medium20;
                        }
                        part FFFFView19 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404299;
                            :>> realization = Medium19;
                        }
                        part FFFFView18 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium18;
                        }
                        part FFFFView17 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium17;
                        }
                        part FFFFView16 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium16;
                        }
                        part FFNFView15 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00199026;
                            :>> realization = Medium15;
                        }
                        part FFNFView14 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404300;
                            :>> realization = Medium14;
                        }
                        part FFNFView13 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404302;
                            :>> realization = Medium13;
                        }
                        part FFNFView12 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium12;
                        }
                        part FFNFView11 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404308;
                            :>> realization = Medium11;
                        }
                        part FFNFView10 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404312;
                            :>> realization = Medium10;
                        }
                        part FFNFView9 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404316;
                            :>> realization = Medium9;
                        }
                        part FFNFView8 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404321;
                            :>> realization = Medium8;
                        }
                        part FFNFView7 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404327;
                            :>> realization = Medium7;
                        }
                        part FFNFView6 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404333;
                            :>> realization = Medium6;
                        }
                        part FFNFView5 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404340;
                            :>> realization = Medium5;
                        }
                        part FFNFView4 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404348;
                            :>> realization = Medium4;
                        }
                        part FFNFView3 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404356;
                            :>> realization = Medium3;
                        }
                        part FFNFView2 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404365;
                            :>> realization = Medium2;
                        }
                        part FFNFView1 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404374;
                            :>> realization = Medium1;
                        }
                        part FFNFView0 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404384;
                            :>> realization = Medium0;
                        }
                        part NFSurface : FirstOrderMirrorSurface[1] {
                            :>> order = 5;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 5;
                            :>> mirror = "NF";
                            :>> maxHeight_m = 2.00000e-06;
                            :>> settlingTime_s = 0.00000;
                            :>> maxSlew_m_s = 0.00000;
                            :>> basis = Influences;
                            :>> commands = NFController;
                        }
                        part FFSurface : FirstOrderMirrorSurface[1] {
                            :>> order = 5;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 5;
                            :>> mirror = "FF";
                            :>> maxHeight_m = 2.00000e-06;
                            :>> settlingTime_s = 0.00000;
                            :>> maxSlew_m_s = 0.00000;
                            :>> basis = Influences;
                            :>> commands = FFController;
                        }
                        part FFFFVolume : FresnelFFTPropagation[1] {
                            :>> order = 6;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 6;
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = FFSource;
                            :>> phasePerturbations = (FFFFView31, FFFFView30, FFFFView29, FFFFView28, FFFFView27, FFFFView26, FFFFView25, FFFFView24, FFFFView23, FFFFView22, FFFFView21, FFFFView20, FFFFView19, FFFFView18, FFFFView17, FFFFView16);
                        }
                        part NFNFVolume : FresnelFFTPropagation[1] {
                            :>> order = 7;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 7;
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = NFSource;
                            :>> phasePerturbations = (NFNFView15, NFNFView14, NFNFView13, NFNFView12, NFNFView11, NFNFView10, NFNFView9, NFNFView8, NFNFView7, NFNFView6, NFNFView5, NFNFView4, NFNFView3, NFNFView2, NFNFView1, NFNFView0);
                        }
                        part FFNFVolume : FresnelFFTPropagation[1] {
                            :>> order = 7;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 7;
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = FFFFVolume;
                            :>> phasePerturbations = (FFNFView15, FFNFView14, FFNFView13, FFNFView12, FFNFView11, FFNFView10, FFNFView9, FFNFView8, FFNFView7, FFNFView6, FFNFView5, FFNFView4, FFNFView3, FFNFView2, FFNFView1, FFNFView0);
                        }
                        part NFReturnLaunch : ThinLens[1] {
                            :>> order = 8;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 8;
                            :>> focalLength = 0.0500000;
                            :>> clearAperture = 0.00200000;
                            :>> fftSolver = Compute;
                            :>> inputField = NFNFVolume;
                        }
                        part FFReturnLaunch : ThinLens[1] {
                            :>> order = 8;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 8;
                            :>> focalLength = 0.0500000;
                            :>> clearAperture = 0.00200000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFNFVolume;
                        }
                        part NFReturnPupilRelay1 : ScaledFresnelPropagation[1] {
                            :>> order = 9;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 9;
                            :>> dz = 0.0250000;
                            :>> fftSolver = Compute;
                            :>> inputField = NFReturnLaunch;
                        }
                        part FFReturnPupilRelay1 : ScaledFresnelPropagation[1] {
                            :>> order = 9;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 9;
                            :>> dz = 0.0250000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFReturnLaunch;
                        }
                        part PrimaryConditioner : ThinLens[1] {
                            :>> order = 10;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 10;
                            :>> focalLength = 0.0344444;
                            :>> clearAperture = 0.00000;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimarySource;
                        }
                        part NFReturnPupilRelay2 : ThinLens[1] {
                            :>> order = 10;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 10;
                            :>> focalLength = 0.0250000;
                            :>> clearAperture = 0.00600000;
                            :>> fftSolver = Compute;
                            :>> inputField = NFReturnPupilRelay1;
                        }
                        part FFReturnPupilRelay2 : ThinLens[1] {
                            :>> order = 10;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 10;
                            :>> focalLength = 0.0250000;
                            :>> clearAperture = 0.00600000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFReturnPupilRelay1;
                        }
                        part PrimaryFFDM : DeformableMirror[1] {
                            :>> order = 11;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 11;
                            :>> clearAperture_m = 0.00200000;
                            :>> inputField = PrimaryConditioner;
                            :>> surface = FFSurface;
                        }
                        part NFReturnPupilRelay3 : FresnelFFTPropagation[1] {
                            :>> order = 11;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 11;
                            :>> dz = 0.0500000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = NFReturnPupilRelay2;
                        }
                        part FFReturnPupilRelay3 : FresnelFFTPropagation[1] {
                            :>> order = 11;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 11;
                            :>> dz = 0.0500000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = FFReturnPupilRelay2;
                        }
                        part PrimaryRelayIn : FresnelFFTPropagation[1] {
                            :>> order = 12;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 12;
                            :>> dz = 0.0620000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryFFDM;
                        }
                        part NFReturnPupilRelay4 : ThinLens[1] {
                            :>> order = 12;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 12;
                            :>> focalLength = 0.0250000;
                            :>> clearAperture = 0.00600000;
                            :>> fftSolver = Compute;
                            :>> inputField = NFReturnPupilRelay3;
                        }
                        part FFReturnPupilRelay4 : ThinLens[1] {
                            :>> order = 12;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 12;
                            :>> focalLength = 0.0250000;
                            :>> clearAperture = 0.00600000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFReturnPupilRelay3;
                        }
                        part PrimaryRelayLens : ThinLens[1] {
                            :>> order = 13;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 13;
                            :>> focalLength = 0.0885714;
                            :>> clearAperture = 0.00400000;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryRelayIn;
                        }
                        part NFToNFDM : ScaledFresnelPropagation[1] {
                            :>> order = 13;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 13;
                            :>> dz = 0.0250000;
                            :>> fftSolver = Compute;
                            :>> inputField = NFReturnPupilRelay4;
                        }
                        part FFToNFDM : ScaledFresnelPropagation[1] {
                            :>> order = 13;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 13;
                            :>> dz = 0.0250000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFReturnPupilRelay4;
                        }
                        part PrimaryRelayOut : FresnelFFTPropagation[1] {
                            :>> order = 14;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 14;
                            :>> dz = 0.0100000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryRelayLens;
                        }
                        part NFReturnNFDM : DeformableMirror[1] {
                            :>> order = 14;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 14;
                            :>> clearAperture_m = 0.00200000;
                            :>> inputField = NFToNFDM;
                            :>> surface = NFSurface;
                        }
                        part FFReturnNFDM : DeformableMirror[1] {
                            :>> order = 14;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 14;
                            :>> clearAperture_m = 0.00200000;
                            :>> inputField = FFToNFDM;
                            :>> surface = NFSurface;
                        }
                        part PrimaryNFDM : DeformableMirror[1] {
                            :>> order = 15;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 15;
                            :>> clearAperture_m = 0.00200000;
                            :>> inputField = PrimaryRelayOut;
                            :>> surface = NFSurface;
                        }
                        part FFRelayIn : FresnelFFTPropagation[1] {
                            :>> order = 15;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 15;
                            :>> dz = 0.0100000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = FFReturnNFDM;
                        }
                        part PrimaryPupilRelay1 : ScaledFresnelPropagation[1] {
                            :>> order = 16;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 16;
                            :>> dz = 0.0250000;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryNFDM;
                        }
                        part FFRelayLens : ThinLens[1] {
                            :>> order = 16;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 16;
                            :>> focalLength = 0.0885714;
                            :>> clearAperture = 0.00400000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFRelayIn;
                        }
                        part PrimaryPupilRelay2 : ThinLens[1] {
                            :>> order = 17;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 17;
                            :>> focalLength = 0.0250000;
                            :>> clearAperture = 0.00600000;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryPupilRelay1;
                        }
                        part FFRelayOut : FresnelFFTPropagation[1] {
                            :>> order = 17;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 17;
                            :>> dz = 0.0620000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = FFRelayLens;
                        }
                        part PrimaryPupilRelay3 : FresnelFFTPropagation[1] {
                            :>> order = 18;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 18;
                            :>> dz = 0.0500000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryPupilRelay2;
                        }
                        part FFReturnFFDM : DeformableMirror[1] {
                            :>> order = 18;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 18;
                            :>> clearAperture_m = 0.00200000;
                            :>> inputField = FFRelayOut;
                            :>> surface = FFSurface;
                        }
                        part PrimaryPupilRelay4 : ThinLens[1] {
                            :>> order = 19;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 19;
                            :>> focalLength = 0.0250000;
                            :>> clearAperture = 0.00600000;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryPupilRelay3;
                        }
                        part NFWfsRelayIn : FresnelFFTPropagation[1] {
                            :>> order = 19;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 19;
                            :>> dz = 0.0500000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = NFReturnNFDM;
                        }
                        part FFWfsRelayIn : ScaledFresnelPropagation[1] {
                            :>> order = 19;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 19;
                            :>> dz = 0.0500000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFReturnFFDM;
                        }
                        part PrimaryToLaunch : ScaledFresnelPropagation[1] {
                            :>> order = 20;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 20;
                            :>> dz = 0.0250000;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryPupilRelay4;
                        }
                        part NFWfsRelayA : ThinLens[1] {
                            :>> order = 20;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 20;
                            :>> focalLength = 0.0500000;
                            :>> clearAperture = 0.00000;
                            :>> fftSolver = Compute;
                            :>> inputField = NFWfsRelayIn;
                        }
                        part FFWfsRelayA : ThinLens[1] {
                            :>> order = 20;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 20;
                            :>> focalLength = 0.0500000;
                            :>> clearAperture = 0.00000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFWfsRelayIn;
                        }
                        part PrimaryLaunchLens : ThinLens[1] {
                            :>> order = 21;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 21;
                            :>> focalLength = 0.0500000;
                            :>> clearAperture = 0.00200000;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryToLaunch;
                        }
                        part NFWfsRelayMiddle : FresnelFFTPropagation[1] {
                            :>> order = 21;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 21;
                            :>> dz = 0.100000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = NFWfsRelayA;
                        }
                        part FFWfsRelayMiddle : FresnelFFTPropagation[1] {
                            :>> order = 21;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 21;
                            :>> dz = 0.100000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = FFWfsRelayA;
                        }
                        part NFWfsRelayB : ThinLens[1] {
                            :>> order = 22;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 22;
                            :>> focalLength = 0.0500000;
                            :>> clearAperture = 0.00000;
                            :>> fftSolver = Compute;
                            :>> inputField = NFWfsRelayMiddle;
                        }
                        part FFWfsRelayB : ThinLens[1] {
                            :>> order = 22;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 22;
                            :>> focalLength = 0.0500000;
                            :>> clearAperture = 0.00000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFWfsRelayMiddle;
                        }
                        part NFWfsRelayOut : FresnelFFTPropagation[1] {
                            :>> order = 23;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 23;
                            :>> dz = 0.0500000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = NFWfsRelayB;
                        }
                        part FFWfsRelayOut : ScaledFresnelPropagation[1] {
                            :>> order = 23;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 23;
                            :>> dz = 0.0500000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFWfsRelayB;
                        }
                        part NFPupil : ThinLens[1] {
                            :>> order = 24;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 24;
                            :>> focalLength = -0.207939;
                            :>> clearAperture = 0.00000;
                            :>> fftSolver = Compute;
                            :>> inputField = NFWfsRelayOut;
                        }
                        part FFPupil : ThinLens[1] {
                            :>> order = 24;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 24;
                            :>> focalLength = 0.0226126;
                            :>> clearAperture = 0.00000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFWfsRelayOut;
                        }
                        part PrimaryNFVolume : FresnelFFTPropagation[1] {
                            :>> order = 25;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 25;
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryLaunchLens;
                            :>> phasePerturbations = (PrimaryNFView0, PrimaryNFView1, PrimaryNFView2, PrimaryNFView3, PrimaryNFView4, PrimaryNFView5, PrimaryNFView6, PrimaryNFView7, PrimaryNFView8, PrimaryNFView9, PrimaryNFView10, PrimaryNFView11, PrimaryNFView12, PrimaryNFView13, PrimaryNFView14, PrimaryNFView15);
                        }
                        part NFWfsPort : BeamSplitterOutput[1] {
                            :>> order = 25;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 25;
                            :>> planeName = "NFPupil";
                            :>> 'port' = "reflected";
                            :>> splitter = NFReceiverSplit;
                        }
                        part NFScorePort : BeamSplitterOutput[1] {
                            :>> order = 25;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 25;
                            :>> planeName = "NFBeaconScore";
                            :>> 'port' = "transmitted";
                            :>> splitter = NFReceiverSplit;
                        }
                        part FFWfsPort : BeamSplitterOutput[1] {
                            :>> order = 25;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 25;
                            :>> planeName = "FFPupil";
                            :>> 'port' = "reflected";
                            :>> splitter = FFReceiverSplit;
                        }
                        part FFScorePort : BeamSplitterOutput[1] {
                            :>> order = 25;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 25;
                            :>> planeName = "FFBeaconScore";
                            :>> 'port' = "transmitted";
                            :>> splitter = FFReceiverSplit;
                        }
                        part PrimaryFFVolume : FresnelFFTPropagation[1] {
                            :>> order = 26;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 26;
                            :>> planeName = "PrimaryScoringPlane";
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryNFVolume;
                            :>> phasePerturbations = (PrimaryFFView16, PrimaryFFView17, PrimaryFFView18, PrimaryFFView19, PrimaryFFView20, PrimaryFFView21, PrimaryFFView22, PrimaryFFView23, PrimaryFFView24, PrimaryFFView25, PrimaryFFView26, PrimaryFFView27, PrimaryFFView28, PrimaryFFView29, PrimaryFFView30, PrimaryFFView31);
                        }
                        part NFPupilRefinement : FourierGridRefinement[1] {
                            :>> order = 29;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 29;
                            :>> outputColumns = 2560;
                            :>> outputRows = 2560;
                            :>> inputField = NFWfsPort;
                        }
                        part FFPupilRefinement : FourierGridRefinement[1] {
                            :>> order = 29;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 29;
                            :>> outputColumns = 2560;
                            :>> outputRows = 2560;
                            :>> inputField = FFWfsPort;
                        }
                        part NFArray : LensletArray[1] {
                            :>> order = 30;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 30;
                            :>> geometry = NFLenslets;
                            :>> inputField = NFPupilRefinement;
                        }
                        part FFArray : LensletArray[1] {
                            :>> order = 30;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 30;
                            :>> geometry = FFLenslets;
                            :>> inputField = FFPupilRefinement;
                        }
                        part NFFocal : ScaledFresnelPropagation[1] {
                            :>> order = 31;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 31;
                            :>> dz = 0.00600000;
                            :>> fftSolver = Compute;
                            :>> inputField = NFArray;
                        }
                        part FFFocal : ScaledFresnelPropagation[1] {
                            :>> order = 31;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 31;
                            :>> dz = 0.00600000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFArray;
                        }
                        part NFCamera : PhysicalCamera[1] {
                            :>> order = 32;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 32;
                            :>> exposure = 0.00200000;
                            :>> adcBits = 16;
                            :>> samplingMode = "integrated";
                            :>> frameRate = 500.000;
                            :>> fpaColumns = 320;
                            :>> fpaRows = 320;
                            :>> geometryMode = "physical";
                            :>> signalMode = "physical";
                            :>> pixelPitchX = 5.00000e-06;
                            :>> pixelPitchY = 5.00000e-06;
                            :>> detectorCore = NFDetector;
                            :>> propagation = NFFocal;
                        }
                        part FFCamera : PhysicalCamera[1] {
                            :>> order = 32;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 32;
                            :>> exposure = 0.00200000;
                            :>> adcBits = 16;
                            :>> samplingMode = "integrated";
                            :>> frameRate = 500.000;
                            :>> fpaColumns = 320;
                            :>> fpaRows = 320;
                            :>> geometryMode = "physical";
                            :>> signalMode = "physical";
                            :>> pixelPitchX = 5.00000e-06;
                            :>> pixelPitchY = 5.00000e-06;
                            :>> detectorCore = FFDetector;
                            :>> propagation = FFFocal;
                        }
                        part NFWfs : ShackHartmannWfs[1] {
                            :>> order = 33;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 33;
                            :>> referencePlane = "NFPupil";
                            :>> calibration = "approved-NF-centroid";
                            :>> biasAdu = 100.000;
                            :>> electronsPerAdu = 152.590;
                            :>> readNoiseElectrons = 1.00000;
                            :>> minimumFluxAdu = 50.0000;
                            :>> referenceX_m = (-0.000480000, -0.000238284, 5.26668e-08, 0.000238232, 0.000480000, -0.000475809, -0.000238238, 9.14163e-09, 0.000238192, 0.000475805, -0.000475733, -0.000238184, 3.48019e-08, 0.000238210, 0.000475748, -0.000475802, -0.000238234, 4.84971e-08, 0.000238186, 0.000475793, -0.000480000, -0.000238271, 5.77988e-08, 0.000238262, 0.000480000);
                            :>> referenceY_m = (-0.000480000, -0.000475785, -0.000475768, -0.000475788, -0.000480000, -0.000238263, -0.000238215, -0.000238161, -0.000238221, -0.000238275, -1.33193e-09, -1.61826e-08, 1.66694e-08, 7.11030e-09, 1.56884e-08, 0.000238237, 0.000238197, 0.000238187, 0.000238193, 0.000238280, 0.000480000, 0.000475787, 0.000475751, 0.000475787, 0.000480000);
                            :>> enabledSubapertures = (0, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 0);
                            :>> camera = NFCamera;
                            :>> geometry = NFLenslets;
                        }
                        part FFWfs : ShackHartmannWfs[1] {
                            :>> order = 33;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 33;
                            :>> referencePlane = "FFPupil";
                            :>> calibration = "approved-FF-centroid";
                            :>> biasAdu = 100.000;
                            :>> electronsPerAdu = 152.590;
                            :>> readNoiseElectrons = 1.00000;
                            :>> minimumFluxAdu = 50.0000;
                            :>> referenceX_m = (-0.000480000, -0.000234975, -2.13289e-08, 0.000234952, 0.000480000, -0.000468747, -0.000238529, -3.03182e-08, 0.000238528, 0.000468786, -0.000472427, -0.000238869, -1.34250e-08, 0.000238812, 0.000472466, -0.000468723, -0.000238526, -5.24022e-09, 0.000238481, 0.000468809, -0.000480000, -0.000234926, -2.09981e-08, 0.000234906, 0.000480000);
                            :>> referenceY_m = (-0.000480000, -0.000468765, -0.000472403, -0.000468792, -0.000480000, -0.000234996, -0.000238572, -0.000238867, -0.000238562, -0.000234961, -2.20750e-08, 2.29350e-08, 1.38595e-08, -2.93445e-10, -2.75471e-08, 0.000234977, 0.000238545, 0.000238848, 0.000238554, 0.000234972, 0.000480000, 0.000468805, 0.000472418, 0.000468742, 0.000480000);
                            :>> enabledSubapertures = (0, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 0);
                            :>> camera = FFCamera;
                            :>> geometry = FFLenslets;
                        }
                        part NFEstimate : WeightedLeastSquaresReconstructor[1] {
                            :>> order = 34;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 34;
                            :>> referencePlane = "NFPupil";
                            :>> calibration = "approved-NF-centroid";
                            :>> reconstructionIdentity = "9b23091efd2f1a5ff825397693ba5cbf518cc2c502af5800269e90dc8f720a79";
                            :>> regularization = 1.00000e-08;
                            :>> processingLatency_s = 0.00200000;
                            :>> response = (0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 17.0227, 3064.55, -5420.03, -3940.17, -2806.24, 7084.80, 6998.57, 3961.80, -5124.45, 1793.40, -7212.00, -6448.40, 6148.40, 10411.1, 2938.06, -1.57756, -2585.29, -7657.49, 5420.12, -5272.22, 14866.5, 6727.16, -6807.45, 10457.6, -15283.4, -13374.9, 11795.2, -2016.99, -3.47513, 3106.31, -5558.93, 18.5679, -15.9014, 13.7792, -37.3780, -1366.58, -7030.79, 7569.89, 4560.02, 37.6887, 3.67019, 21.1553, 2924.29, -9.62527, 20.0874, -7622.19, 5401.92, -6904.66, 13185.4, -5.26961, 44.1807, -48.2107, -3.54492, -5652.97, 11557.9, -7575.65, -26.7740, 3067.19, -5417.29, 3978.52, 2799.04, -7067.50, -7050.20, 3994.62, -5148.86, 1787.43, -7208.99, 6415.82, -6181.69, -10413.4, 2931.20, -0.117774, 2575.97, -7655.61, 5391.34, -5279.79, 14742.7, -6682.11, 6764.74, -10509.5, 15208.1, -13361.5, 11708.3, -2041.79, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, -9.99720, 2928.47, -2582.57, -7598.61, -5374.21, 6752.70, 6679.21, 14746.1, 5217.31, -10449.3, -15166.6, -13296.4, -11721.2, -2007.44, 3060.85, 17.0905, -5444.16, -3969.29, 2801.56, 5161.94, 3989.86, 7021.88, -7085.69, -1773.94, -7185.48, -6412.52, -6156.24, 10472.3, 3.86770, 3053.99, -2690.48, -3918.35, -2792.00, 3493.37, 3488.18, -1084.95, 38.9316, -1866.82, 1957.87, 5799.01, 6061.17, 1929.80, 3037.41, 4.23753, -2687.81, -3891.10, 2767.32, -23.8357, -1085.86, 3472.41, -3478.84, 1851.05, 1957.83, 5772.16, -6056.69, 1916.20, 1.32520, 3086.43, -2743.70, 0.867232, 1.93701, 6.04945, -8.89287, -6452.29, -1759.80, 998.028, 7805.00, -8.88347, 6.61165, 15.3867, 3038.45, 0.936197, -0.599150, -3913.77, 2766.43, -1706.95, -2743.44, -12.7463, 0.565941, -2.90774, -5.32823, 9766.58, -5975.09, -896.605, -1.33221, 3028.67, -2674.99, 3880.24, 2764.57, -3471.40, -3470.22, -1068.67, 33.0735, -1844.03, 1970.42, -5756.84, -6007.63, -1906.53, 3027.66, 0.819199, 2668.75, -3876.65, 2764.76, -50.4791, -1066.84, -3454.52, 3469.55, -1856.68, -1953.52, 5748.40, -6009.04, 1889.98, 11.8220, 2916.68, -2535.81, 7571.29, 5406.08, -6706.51, -6671.89, 14710.6, 5249.43, -10298.0, -15137.3, 13260.5, 11549.6, 2026.21, 3061.92, -12.9193, 5427.77, -3936.00, 2790.67, 5117.69, 3952.66, -6985.29, 7073.27, 1715.49, 7148.93, -6350.49, -6096.40, 10410.9, -8.92299, 2905.71, 20.4859, -7577.74, -5363.13, -12.2859, 16.6747, 13067.3, 6868.44, 4.86273, 9.67969, -5629.95, -11508.3, -7515.44, 3089.77, -1.31219, -5532.64, 14.8308, 16.4188, 6994.84, -1341.12, -7.80909, -11.9598, -7509.20, 4529.29, -7.60242, -6.44759, -17.6300, -6.88091, 3053.33, 6.63485, -3936.61, -2786.54, 0.689644, 8.54815, -2752.61, 1720.50, -3.03845, -7.59818, 9833.10, 6021.00, -915.304, 3081.57, -5.36211, -2742.80, 6.84699, 3.11396, 1755.28, -6440.12, 2.72073, -5.26231, -988.715, 7806.58, -20.0081, -10.5055, 2.24473, 4.64007, 3085.17, 1.49893, -0.741476, 0.410194, 1.99252, -13.5994, -8197.44, -36.2574, -0.903197, 0.468144, 4.43003, 0.917829, -2.39748, 3081.42, 3.68607, 2.34029, -0.708261, 0.193215, 39.6414, -8186.66, -5.24383, -1.93916, -1.34470, -4.47861, -1.06000, -2.47846, -0.694931, 3.06687, 3036.93, 0.911838, 3911.39, 2767.34, 4.90703, -3.41917, -2755.33, 1707.41, -3.11560, -8.60229, -9765.59, -5990.88, 896.827, 3077.19, 3.19758, 2734.70, 3.91222, 3.40221, 1748.40, -6430.05, -0.285909, 3.52624, 996.208, -7784.69, -6.58034, -13.0354, 1.34574, -4.99091, 2888.62, 3.04192, 7549.00, 5335.41, -12.0827, 8.54677, 13011.4, 6841.15, 7.73349, -6.90713, 5541.22, 11401.6, 7498.13, 3096.19, -8.37261, 5543.63, -4.94661, -19.2489, 7000.23, -1334.02, -4.90539, 4.31947, 7485.29, -4498.49, -35.3305, -8.25057, -10.9313, 5.27456, 2920.67, 2563.12, -7600.81, -5359.96, -6721.18, -6636.45, 14696.1, 5248.78, 10384.1, 15169.3, -13319.7, -11585.0, -2004.17, 3058.20, -22.8728, -5439.86, 3956.79, -2796.03, 5138.49, 3994.64, -7017.36, 7074.23, -1764.95, -7170.45, 6335.07, 6149.77, -10385.3, -0.443316, 3039.66, 2679.00, -3897.05, -2779.13, -3489.83, -3497.33, -1071.18, 36.6906, 1855.28, -1940.70, 5775.50, 6026.80, 1920.74, 3043.35, 2.45865, -2687.51, 3900.88, -2779.97, -27.2843, -1063.54, -3483.43, 3487.38, 1855.10, 1971.20, -5767.82, 6027.48, -1939.79, -6.71486, 3096.26, 2754.07, -7.89772, 5.58471, 4.65786, 6.08711, -6476.76, -1764.46, -1007.23, -7834.62, 11.2385, -10.3568, -5.32990, 3033.31, -8.34817, -6.51508, 3911.07, -2764.86, -1710.58, -2739.28, 25.0486, 3.12843, -0.292901, 21.0720, -9777.26, 5983.23, 898.104, -0.748875, 3028.65, 2670.51, 3878.99, 2761.37, 3462.90, 3448.11, -1079.17, 39.6770, 1848.16, -1957.10, -5736.22, -6003.84, -1908.12, 3033.34, -4.17674, 2670.27, 3883.94, -2768.00, -35.4235, -1081.83, 3457.09, -3476.01, -1853.57, -1953.17, -5759.29, 6044.33, -1909.60, -8.15197, 2915.75, 2564.33, 7579.14, 5377.30, 6725.60, 6657.12, 14701.9, 5218.97, 10366.8, 15117.9, 13272.9, 11649.2, 2019.76, 3068.45, 11.6335, 5438.13, 3970.57, -2797.60, 5151.22, 3982.53, 7006.31, -7031.23, 1702.12, 7136.55, 6339.11, 6108.12, -10425.4, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, -32.6390, 3076.17, 5446.24, -3961.89, -2795.87, -7087.06, -7096.86, 4066.61, -5145.79, -1778.37, 7216.58, -6419.84, 6179.64, 10436.5, 2924.15, 0.513127, -2573.02, 7577.49, -5405.87, -5252.17, 14740.7, -6703.62, 6745.76, 10435.3, -15185.2, 13417.0, -11582.1, 2036.03, -4.89851, 3103.87, 5555.61, -4.48533, 9.91774, 4.00305, -15.2801, -1345.59, -7011.13, -7517.10, -4537.53, -19.6007, 48.2467, 16.4750, 2922.26, 1.63117, 8.45598, 7614.86, -5392.82, -6900.90, 13183.7, -5.16791, -18.7970, 10.1243, 22.1874, 5586.94, -11539.1, 7571.29, 13.4239, 3056.00, 5440.77, 3934.71, 2820.60, 7093.39, 7018.60, 4012.62, -5076.73, -1788.23, 7216.43, 6340.92, -6055.54, -10447.4, 2935.54, -3.62063, 2559.77, 7625.89, -5388.47, -5276.62, 14761.2, 6707.94, -6777.57, -10459.5, 15173.1, 13358.3, -11663.7, 1990.78, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000);
                            :>> basis = Modes;
                            :>> sensor = NFWfs;
                        }
                        part FFEstimate : WeightedLeastSquaresReconstructor[1] {
                            :>> order = 34;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 34;
                            :>> referencePlane = "FFPupil";
                            :>> calibration = "approved-FF-centroid";
                            :>> reconstructionIdentity = "26ef15c55f4a7d56c860c2f59d17a084b2569c3ed4056f6685ba21e40a28197e";
                            :>> regularization = 1.00000e-08;
                            :>> processingLatency_s = 0.00200000;
                            :>> response = (0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 9.27287, 3062.41, -5112.48, -3626.61, -2567.69, 6051.88, 5993.39, 2537.36, -4494.90, 1603.09, -3513.12, -3438.42, 6215.19, 8584.73, 2774.06, -4.54454, -2292.45, -7104.28, 4863.34, -4661.78, 12466.6, 5664.01, -5642.96, 8441.82, -11762.3, -8431.97, 8126.70, -1929.12, 1.12762, 3132.85, -5208.37, -2.02580, -8.92970, 35.9082, -0.0105681, -2145.83, -6224.91, 6216.50, 6089.62, 25.8257, -40.5339, 47.7443, 2816.22, 9.44841, -13.1152, -7024.38, 4948.49, -6031.43, 10689.2, 11.9567, -10.5614, -10.1299, -4.56406, -1692.50, 7476.99, -6209.10, 3.66940, 3040.58, -5121.01, 3623.65, 2617.04, -6035.42, -5981.08, 2544.19, -4460.88, 1706.04, -3505.83, 3602.90, -6216.85, -8621.25, 2767.02, 9.24241, 2272.29, -7082.31, 4851.16, -4619.86, 12486.6, -5649.18, 5660.04, -8489.85, 11641.8, -8356.06, 7940.85, -1971.21, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, -4.48352, 2772.14, -2246.12, -7116.40, -4890.07, 5655.43, 5662.76, 12560.4, 4627.61, -8479.53, -11745.3, -8394.28, -8124.39, -1866.36, 3083.01, -13.2991, -5167.10, -3682.19, 2620.11, 4490.95, 2548.62, 6021.31, -6141.59, -1633.35, -3394.08, -3603.18, -6272.89, 8687.05, -5.41692, 3046.50, -2692.62, -3924.40, -2800.16, 3456.89, 3476.71, -1078.59, 67.6885, -1859.21, 2086.72, 5867.03, 6044.47, 1819.89, 3063.28, -11.1010, -2701.83, -3941.45, 2813.70, -79.8075, -1077.54, 3496.33, -3471.59, 1873.43, 2102.19, 5894.92, -6070.86, 1813.62, 2.50458, 3048.99, -2748.99, -5.89045, 2.03239, -0.110472, 3.89333, -6340.75, -1818.92, 1067.17, 7773.80, 7.36212, -1.33736, 5.69807, 3056.29, 0.675339, -3.27024, -3996.41, 2818.94, -1806.06, -2583.58, 6.56458, -1.06851, 2.89678, 2.69169, 9737.01, -5912.02, -984.426, 14.0174, 3054.74, -2690.78, 3928.02, 2814.49, -3460.87, -3456.30, -1063.02, 87.1436, -1870.94, 2086.02, -5884.75, -6059.07, -1815.72, 3044.39, 14.6677, 2693.52, -3920.29, 2807.11, -73.6729, -1063.20, -3461.91, 3462.20, -1872.58, -2087.61, 5868.78, -6048.04, 1818.13, -24.8385, 2800.87, -2301.72, 7148.45, 4878.74, -5694.48, -5740.51, 12667.7, 4639.48, -8524.39, -11776.3, 8356.46, 8073.13, 1943.24, 3052.64, -8.39375, 5109.38, -3712.72, 2546.58, 4469.57, 2508.17, -6066.07, 6062.49, 1652.61, 3575.58, -3668.22, -6286.40, 8597.37, 9.76783, 2823.82, 10.6970, -6986.81, -4943.18, 0.678521, -9.88122, 10762.0, 6053.97, -23.6150, -26.0452, -1678.23, -7481.17, -6222.80, 3134.99, 5.87741, -5246.74, 19.2680, 0.917857, 6252.10, -2132.50, 9.36761, -2.15753, -6280.78, 6105.54, -22.7312, 5.58580, 3.70884, -3.39350, 3039.03, 0.959854, -3963.34, -2799.29, 0.337471, -0.802781, -2554.57, 1789.28, 7.98481, 5.23789, 9664.21, 5870.39, -973.844, 3066.22, -4.01875, -2762.64, 8.65430, 2.56465, 1825.94, -6362.78, 1.23836, -3.70547, -1079.26, 7819.10, -17.6384, -13.9742, -1.09880, 2.19366, 3076.50, -1.07332, 1.17497, 0.615153, 3.19987, -11.2061, -8120.55, -42.7886, -0.771112, 3.33633, -7.56855, -5.10257, 0.937857, 3090.56, 2.01445, -3.37285, -0.826081, -1.38260, 43.8878, -8157.65, -8.67419, -0.648488, -4.05163, 14.6508, 1.77962, 5.63427, 2.25979, 1.54717, 3065.77, 3.55468, 4004.40, 2829.81, 2.80634, 6.94469, -2573.13, 1803.42, 2.16446, -14.5560, -9758.65, -5929.45, 981.614, 3068.20, 5.54253, 2765.38, 3.67241, 0.865257, 1824.90, -6377.10, -2.90396, 1.75001, 1072.50, -7814.43, -16.8561, -13.6341, -5.31666, 2.17637, 2852.30, -3.38555, 7073.03, 4989.11, 3.79334, 20.0886, 10830.3, 6059.67, -20.1886, -20.4859, 1757.79, 7588.84, 6202.43, 3144.41, -2.82409, 5245.31, -1.65618, -3.47077, 6259.46, -2149.35, -17.0089, -25.8586, 6257.88, -6139.53, -71.8742, -11.9295, -14.8639, -14.2987, 2762.78, 2261.51, -7137.25, -4896.64, -5634.13, -5673.65, 12548.5, 4708.84, 8619.28, 11779.2, -8341.51, -8187.68, -1948.05, 3053.95, -13.2338, -5127.06, 3671.12, -2575.23, 4500.03, 2544.77, -6119.26, 6068.46, -1685.18, -3464.45, 3576.14, 6335.64, -8638.12, 3.92712, 3045.40, 2695.36, -3926.83, -2795.32, -3452.53, -3467.88, -1058.67, 67.6308, 1854.08, -2073.85, 5861.44, 6049.37, 1827.56, 3056.71, -4.35102, -2706.47, 3945.60, -2800.36, -63.5945, -1066.55, -3472.14, 3469.29, 1855.41, 2099.50, -5898.62, 6026.62, -1820.51, 6.92573, 3061.10, 2762.30, 8.97085, -4.94485, -4.60062, -7.35906, -6350.75, -1824.00, -1068.63, -7804.52, -17.4713, 19.4221, 0.582797, 3060.61, 3.96621, 3.48179, 4001.24, -2822.11, -1805.72, -2576.61, -5.45387, -4.02779, 7.33233, -21.9733, -9742.19, 5915.72, 980.689, 1.66626, 3043.66, 2689.47, 3935.07, 2787.90, 3449.27, 3451.41, -1042.50, 75.4348, 1861.16, -2082.05, -5884.34, -6009.72, -1832.03, 3059.85, 0.632055, 2708.03, 3947.83, -2806.99, -67.8484, -1068.03, 3489.90, -3466.82, -1864.44, -2081.88, -5905.78, 6039.66, -1826.18, 12.3094, 2800.00, 2280.66, 7118.98, 4884.68, 5708.51, 5761.36, 12630.7, 4658.97, 8594.60, 11638.5, 8377.59, 8026.05, 2001.11, 3051.69, 12.3635, 5126.86, 3685.31, -2564.14, 4506.50, 2563.82, 6125.84, -6019.94, 1639.69, 3512.91, 3645.47, 6397.24, -8634.59, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, -15.6024, 3064.27, 5117.39, -3710.46, -2602.67, -6090.53, -6141.95, 2535.60, -4517.29, -1649.97, 3464.67, -3536.24, 6240.47, 8627.84, 2753.85, -9.45717, -2270.32, 7060.50, -4872.38, -4643.84, 12498.1, -5670.94, 5626.01, 8494.56, -11619.4, 8242.74, -8046.72, 1869.52, -8.92153, 3118.50, 5195.34, -26.3720, 16.5071, -1.98348, -31.5356, -2126.77, -6170.38, -6260.44, -6060.98, -35.1413, 3.96611, -9.48342, 2810.96, 3.64763, 2.09137, 7017.96, -4951.42, -6035.65, 10750.9, -17.0033, -8.39935, 50.7209, 83.1199, 1729.31, -7499.25, 6197.00, 28.9217, 3049.14, 5112.47, 3646.84, 2549.20, 6079.35, 6085.91, 2553.76, -4436.16, -1662.99, 3456.89, 3548.53, -6269.65, -8720.63, 2777.45, 16.3124, 2295.02, 7009.02, -4877.93, -4699.74, 12561.9, 5731.16, -5709.42, -8574.92, 11669.2, 8435.14, -8111.09, 2022.72, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000);
                            :>> basis = Modes;
                            :>> sensor = FFWfs;
                        }
                        part NFMapper : LinearCommandMapper[1] {
                            :>> order = 40;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 40;
                            :>> planes = ("NFPupil");
                            :>> basisIdentities = ("zernike-nm-rms-v1:4:0.00059999999999999995:0:0");
                            :>> calibrations = ("approved-NF-centroid");
                            :>> reconstructionIdentities = ("9b23091efd2f1a5ff825397693ba5cbf518cc2c502af5800269e90dc8f720a79");
                            :>> mirrors = ("NF");
                            :>> mirrorBasisIdentities = ("gaussian:4:4:0.00026666666666666668:0.00023333333333333333:0:0");
                            :>> sizes = (16);
                            :>> response = (0.271475, 0.418715, 0.418291, 0.271693, 0.132016, 0.137205, 0.137613, 0.131181, -0.130450, -0.137499, -0.136903, -0.131056, -0.272766, -0.419670, -0.419132, -0.271520, 0.271802, 0.130637, -0.131548, -0.272393, 0.418336, 0.136554, -0.137165, -0.420543, 0.419450, 0.136480, -0.135853, -0.418673, 0.272809, 0.130827, -0.130358, -0.271685, 0.257518, 0.146157, -0.146658, -0.255896, 0.146591, 0.0719595, -0.0709752, -0.145911, -0.145296, -0.0702984, 0.0696372, 0.145494, -0.256641, -0.145596, 0.145261, 0.255578, 0.0663706, -0.0487342, -0.0484220, 0.0669978, -0.0484690, -0.355676, -0.354839, -0.0486967, -0.0488065, -0.356380, -0.354593, -0.0487512, 0.0670920, -0.0492328, -0.0490632, 0.0670696, 0.000907072, -0.210926, -0.209823, -0.000751908, 0.209326, -0.000237436, 0.000872060, 0.209617, 0.209766, 0.00115422, 0.000624749, 0.208707, 0.000501097, -0.209957, -0.209791, 0.000168261, 0.138143, -0.115712, -0.115914, 0.137375, 0.162158, 0.0379582, 0.0376250, 0.163210, -0.162343, -0.0375980, -0.0380816, -0.162355, -0.137962, 0.116571, 0.115812, -0.137370, -0.00269676, -0.154004, -0.153841, -0.00244120, -0.0575152, -0.250301, -0.250024, -0.0574889, 0.0579338, 0.249536, 0.250237, 0.0580005, 0.00236687, 0.153550, 0.154124, 0.00287866, -0.00262729, -0.0578731, 0.0578142, 0.00249898, -0.154236, -0.249661, 0.250063, 0.152896, -0.154002, -0.250578, 0.250728, 0.153630, -0.00212169, -0.0581466, 0.0577329, 0.00210470, -0.137647, -0.163285, 0.163298, 0.138441, 0.116166, -0.0384271, 0.0384478, -0.116244, 0.116122, -0.0362475, 0.0375770, -0.116161, -0.138940, -0.163430, 0.163367, 0.137490, 0.000899878, -0.0711732, 0.0709555, 0.000823956, 0.0709785, -0.000599439, -0.00116072, -0.0707666, -0.0700220, 0.00114972, 0.000638181, 0.0707570, 0.000155238, 0.0725102, -0.0705962, 4.22623e-05, -0.0486234, -0.0753480, 0.0751662, 0.0489008, -0.0752771, -0.0878754, 0.0877338, 0.0752979, 0.0757239, 0.0883503, -0.0883946, -0.0755827, 0.0485237, 0.0756686, -0.0754619, -0.0485565, -0.0302521, -0.0462930, -0.0458866, -0.0295681, -0.0463435, 0.112728, 0.113258, -0.0460948, -0.0461060, 0.112603, 0.113448, -0.0464498, -0.0303067, -0.0461377, -0.0460743, -0.0299158, -2.34074e-05, 0.0889827, 0.0897044, 5.82089e-05, -0.0895154, -0.000180054, 0.000453687, -0.0895042, -0.0897685, 0.000781868, 0.000364728, -0.0893440, 0.000480522, 0.0889296, 0.0893803, -0.000145948, -0.0897950, 0.0259441, 0.0261571, -0.0905909, 0.0266042, -0.0166921, -0.0157585, 0.0262674, 0.0264327, -0.0156891, -0.0165249, 0.0263360, -0.0904038, 0.0266251, 0.0266853, -0.0901505);
                            :>> reference_m = (-7.90589e-12, -7.22078e-12, -3.38693e-12, -4.31340e-12, -1.68206e-12, -1.08066e-12, -2.51994e-13, -4.11993e-12, 4.45591e-12, 4.44094e-12, -3.86511e-12, 1.96664e-12, -5.82374e-12, 9.56638e-12);
                            :>> variances_m2 = (1.37713e-20, 1.43387e-20, 1.03858e-20, 5.23502e-21, 9.95297e-21, 9.20019e-21, 3.25922e-21, 2.91047e-21, 8.77653e-21, 7.71532e-21, 2.33628e-21, 1.75760e-21, 2.04420e-21, 7.69525e-21);
                            :>> regularization = 0.0500000;
                            :>> maxAge_s = 0.0100000;
                            :>> estimators = (NFEstimate);
                        }
                        part FFMapper : LinearCommandMapper[1] {
                            :>> order = 40;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 40;
                            :>> planes = ("FFPupil");
                            :>> basisIdentities = ("zernike-nm-rms-v1:4:0.00059999999999999995:0:0");
                            :>> calibrations = ("approved-FF-centroid");
                            :>> reconstructionIdentities = ("26ef15c55f4a7d56c860c2f59d17a084b2569c3ed4056f6685ba21e40a28197e");
                            :>> mirrors = ("FF");
                            :>> mirrorBasisIdentities = ("gaussian:4:4:0.00026666666666666668:0.00023333333333333333:0:0");
                            :>> sizes = (16);
                            :>> response = (0.297396, 0.414259, 0.415575, 0.299062, 0.108426, 0.00959976, 0.00851933, 0.109094, -0.108605, -0.00891322, -0.00970880, -0.109169, -0.297160, -0.412165, -0.412585, -0.297330, 0.297919, 0.110249, -0.107632, -0.297302, 0.414456, 0.0104149, -0.0105321, -0.412724, 0.414646, 0.00975105, -0.0115161, -0.412611, 0.298194, 0.108380, -0.108652, -0.298015, 0.265288, 0.101476, -0.100643, -0.265760, 0.101314, -0.0153416, 0.0146947, -0.100558, -0.101719, 0.0159353, -0.0165051, 0.103080, -0.264257, -0.104056, 0.102556, 0.264589, 0.0738425, -0.0757649, -0.0767530, 0.0771624, -0.0766057, -0.320051, -0.320538, -0.0762352, -0.0766318, -0.320895, -0.320640, -0.0764780, 0.0753751, -0.0778349, -0.0776387, 0.0762357, -0.000653347, -0.187482, -0.188032, -8.93113e-05, 0.188100, -0.00105676, -4.11524e-05, 0.186882, 0.189851, 0.000807385, -9.03968e-05, 0.190073, -0.00105354, -0.187190, -0.190973, 0.000814446, 0.160203, -0.149200, -0.148807, 0.161147, 0.211980, 0.0691460, 0.0693448, 0.211613, -0.211706, -0.0697714, -0.0678512, -0.210460, -0.162832, 0.149529, 0.148163, -0.161455, 0.0115615, -0.156147, -0.155781, 0.0119860, -0.0718595, -0.322399, -0.323101, -0.0712204, 0.0715650, 0.322675, 0.322418, 0.0706205, -0.0109911, 0.157452, 0.156954, -0.0116870, 0.0116536, -0.0704058, 0.0720998, -0.0112156, -0.156082, -0.322030, 0.322042, 0.157622, -0.156451, -0.322760, 0.321956, 0.157380, 0.0115362, -0.0710883, 0.0715894, -0.0110662, -0.161706, -0.212228, 0.212278, 0.162951, 0.147959, -0.0683795, 0.0704214, -0.148201, 0.148701, -0.0691391, 0.0691263, -0.148781, -0.162255, -0.212839, 0.212558, 0.161625, -0.000712666, -0.113149, 0.113770, 0.000664139, 0.113395, -0.00222231, 2.34924e-05, -0.114386, -0.113632, -0.000971127, 0.00252540, 0.114729, -0.00174804, 0.113607, -0.113181, 0.000330705, -0.0448684, -0.0961558, 0.0967089, 0.0452421, -0.0964953, -0.128525, 0.128503, 0.0966632, 0.0959591, 0.128573, -0.128744, -0.0955938, 0.0456649, 0.0950018, -0.0960551, -0.0458049, -0.0262330, -0.0588369, -0.0590631, -0.0247175, -0.0595326, 0.129864, 0.129040, -0.0591632, -0.0593210, 0.129285, 0.129587, -0.0592277, -0.0258657, -0.0600848, -0.0601902, -0.0251080, -0.000278184, 0.0994721, 0.0993001, -8.18628e-05, -0.0994559, 0.000263609, -7.72661e-05, -0.100168, -0.0988559, 0.000304490, -0.000357359, -0.0983627, -6.66053e-05, 0.0995096, 0.0976198, 0.000237755, -0.112354, 0.0426111, 0.0426448, -0.110934, 0.0419349, -0.0345564, -0.0328296, 0.0440319, 0.0434400, -0.0365135, -0.0347251, 0.0421613, -0.110664, 0.0426555, 0.0418315, -0.111126);
                            :>> reference_m = (2.09627e-12, 6.21230e-12, -2.66687e-12, 1.41462e-12, 1.36172e-11, -3.53862e-12, 1.12851e-12, 1.44460e-12, 4.73201e-13, -6.81362e-13, -5.17789e-12, -1.56766e-14, 3.02056e-12, 6.96699e-12);
                            :>> variances_m2 = (2.09389e-20, 1.91985e-20, 3.22311e-20, 2.20395e-20, 2.91912e-20, 1.49367e-20, 6.63123e-21, 5.84941e-21, 1.49635e-20, 2.28257e-20, 7.67029e-21, 5.46258e-21, 7.12050e-21, 2.21808e-20);
                            :>> regularization = 0.0500000;
                            :>> maxAge_s = 0.0100000;
                            :>> estimators = (FFEstimate);
                        }
                        part NFController : IntegralMirrorController[1] {
                            :>> order = 41;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 41;
                            :>> gain = 0.200000;
                            :>> leak = 0.0100000;
                            :>> commandDelay_s = 0.00400000;
                            :>> maxCommand_m = 2.00000e-06;
                            :>> mapper = NFMapper;
                        }
                        part FFController : IntegralMirrorController[1] {
                            :>> order = 41;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 41;
                            :>> gain = 0.200000;
                            :>> leak = 0.0100000;
                            :>> commandDelay_s = 0.00400000;
                            :>> maxCommand_m = 2.00000e-06;
                            :>> mapper = FFMapper;
                        }
                        part NFMeasurementAudit : SHMeasurementAudit[1] {
                            :>> order = 42;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 42;
                            :>> camera = NFCamera;
                            :>> sensor = NFWfs;
                        }
                        part FFMeasurementAudit : SHMeasurementAudit[1] {
                            :>> order = 42;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 42;
                            :>> camera = FFCamera;
                            :>> sensor = FFWfs;
                        }
                        part NFWavefrontAudit : WavefrontExposureAudit[1] {
                            :>> order = 43;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 43;
                            :>> truthPlane = "NFPupil";
                            :>> nominalPlane = "NFPupil";
                            :>> nominalIdentity = "42bc0de3de6f76745aa5f93a075e2617e7a6289e51eaeb37328ed4ae1445d6be";
                            :>> measurementPlane = "NFPupil";
                            :>> pupilDiameter_m = 0.00120000;
                            :>> basis = Modes;
                            :>> camera = NFCamera;
                            :>> nominalField = NFNominalPupil;
                            :>> reconstructor = NFEstimate;
                            :>> sensor = NFWfs;
                            :>> truthField = NFWfsPort;
                        }
                        part FFWavefrontAudit : WavefrontExposureAudit[1] {
                            :>> order = 43;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 43;
                            :>> truthPlane = "FFPupil";
                            :>> nominalPlane = "FFPupil";
                            :>> nominalIdentity = "e4bc106c8aff3d74f793a7f080954d795d1cda8dab021a3470d51c66227324bb";
                            :>> measurementPlane = "FFPupil";
                            :>> pupilDiameter_m = 0.00120000;
                            :>> basis = Modes;
                            :>> camera = FFCamera;
                            :>> nominalField = FFNominalPupil;
                            :>> reconstructor = FFEstimate;
                            :>> sensor = FFWfs;
                            :>> truthField = FFWfsPort;
                        }
                        part PrimaryScore : NativeFieldMetrics[1] {
                            :>> order = 44;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 44;
                            :>> inputField = PrimaryFFVolume;
                            :>> referenceField = PrimaryNominal;
                        }
                        part NFBeaconScore : NativeFieldMetrics[1] {
                            :>> order = 44;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 44;
                            :>> inputField = NFScorePort;
                            :>> referenceField = NFNominalBeacon;
                        }
                        part FFBeaconScore : NativeFieldMetrics[1] {
                            :>> order = 44;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 44;
                            :>> inputField = FFScorePort;
                            :>> referenceField = FFNominalBeacon;
                        }
                        part PrimaryAcceptance : NativeFieldMetrics[1] {
                            :>> order = 44;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 44;
                            :>> metricWidth_m = 0.00100000;
                            :>> metricHeight_m = 0.00100000;
                            :>> inputField = PrimaryFFVolume;
                            :>> referenceField = PrimaryNominal;
                        }
                        part PrimaryScoreWriter : FieldMetricsWriter[1] {
                            :>> order = 45;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 45;
                            :>> filename = "primary-metrics.csv";
                            :>> metrics = PrimaryScore;
                        }
                        part NFBeaconScoreWriter : FieldMetricsWriter[1] {
                            :>> order = 45;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 45;
                            :>> filename = "nf-beacon-metrics.csv";
                            :>> metrics = NFBeaconScore;
                        }
                        part FFBeaconScoreWriter : FieldMetricsWriter[1] {
                            :>> order = 45;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 45;
                            :>> filename = "ff-beacon-metrics.csv";
                            :>> metrics = FFBeaconScore;
                        }
                        part PrimaryAcceptanceWriter : FieldMetricsWriter[1] {
                            :>> order = 45;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 45;
                            :>> filename = "primary-acceptance.csv";
                            :>> metrics = PrimaryAcceptance;
                        }
                        part NFSurfaceWriter : MirrorSurfaceWriter[1] {
                            :>> order = 46;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 46;
                            :>> filename = "nf-surface.csv";
                            :>> surface = NFSurface;
                        }
                        part FFSurfaceWriter : MirrorSurfaceWriter[1] {
                            :>> order = 46;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 46;
                            :>> filename = "ff-surface.csv";
                            :>> surface = FFSurface;
                        }
                        part NFWavefrontWriter : WavefrontFrameWriter[1] {
                            :>> order = 47;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 47;
                            :>> prefix = "nf";
                            :>> reconstructor = NFEstimate;
                            :>> sensor = NFWfs;
                        }
                        part FFWavefrontWriter : WavefrontFrameWriter[1] {
                            :>> order = 47;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 47;
                            :>> prefix = "ff";
                            :>> reconstructor = FFEstimate;
                            :>> sensor = FFWfs;
                        }
                        part NFAuditWriter : ExposureAuditWriter[1] {
                            :>> order = 47;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 47;
                            :>> filename = "nf-errors.csv";
                            :>> measurementAudit = NFMeasurementAudit;
                            :>> wavefrontAudit = NFWavefrontAudit;
                        }
                        part FFAuditWriter : ExposureAuditWriter[1] {
                            :>> order = 47;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 47;
                            :>> filename = "ff-errors.csv";
                            :>> measurementAudit = FFMeasurementAudit;
                            :>> wavefrontAudit = FFWavefrontAudit;
                        }
                    }
                }
            }
        }
        package SCAO {
            part AdaptiveOpticsStudy : GlueCore::Executor[1] {
                :>> enableOutput = true;
                :>> threaded = false;
                :>> clevel = "WARN";
                :>> flevel = "INFO";
                :>> seed = 136785556;
                part Bench : GlueCore::System[1] {
                    :>> rate = 500.000;
                    :>> tstart = 0.00000;
                    :>> tstop = 2.04400;
                    part ConfiguredBench : ConfigurationAssembly[1] {
                        doc /* Transparent configuration grouping: the native object order
                           and names remain those of the pinned flat System. Design layout:
                           AdaptiveOpticsStudy::'Optics Layouts'::'SCAO Testbed'. */
                        part Compute : FftSolverFftw[1] {
                        }
                        part Modes : ZernikeWavefrontBasis[1] {
                            :>> degree = 4;
                            :>> radius_m = 0.000600000;
                        }
                        part Influences : GaussianInfluenceBasis[1] {
                            :>> columns = 4;
                            :>> rows = 4;
                            :>> pitch_m = 0.000266667;
                            :>> sigma_m = 0.000233333;
                        }
                        part FFReceiverSplit : BeamSplitter[1] {
                            :>> transmission = 0.800000;
                            :>> reflection = 0.200000;
                            :>> inputField = FFPupil;
                        }
                        part FFLenslets : LensletGeometry[1] {
                            :>> columns = 5;
                            :>> rows = 5;
                            :>> pitchX_m = 0.000240000;
                            :>> pitchY_m = 0.000240000;
                            :>> focalLength_m = 0.00600000;
                            :>> fillFactor = 1.00000;
                        }
                        part FFDetector : DetectorCore[1] {
                            :>> seed = 3800573;
                            :>> independentFixedPatternSeed = true;
                            :>> fixedPatternSeed = 901;
                            :>> qe = 0.500000;
                            :>> fullWell_e = 1.00000e+07;
                            :>> readNoise_e = 1.00000;
                            :>> darkCurrent_e_s = 0.00000;
                            :>> nativeAdcBits = 16;
                            :>> prnuSigma = 0.0200000;
                            :>> dsnuSigma_e = 1.00000;
                            :>> adcBiasAdu = 100.000;
                            :>> diffusionSigmaPx = 0.600000;
                            :>> columnFpnSigma = 0.0100000;
                        }
                        part PrimaryNominal : PinnedNominalFieldSource[1] {
                            :>> order = 1;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 1;
                            :>> planeName = "PrimaryScoringPlane";
                            :>> filename = "nominal/primary-beam-score.bin";
                            :>> fftSolver = Compute;
                        }
                        part FFNominalPupil : PinnedNominalFieldSource[1] {
                            :>> order = 1;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 1;
                            :>> planeName = "FFPupil";
                            :>> filename = "nominal/ff-wfs-pupil.bin";
                            :>> fftSolver = Compute;
                        }
                        part FFNominalBeacon : PinnedNominalFieldSource[1] {
                            :>> order = 1;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 1;
                            :>> planeName = "FFBeaconScore";
                            :>> filename = "nominal/ff-beacon-score.bin";
                            :>> fftSolver = Compute;
                        }
                        part PrimarySource : GaussianLaserSource[1] {
                            :>> order = 2;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 2;
                            :>> gridColumns = 1280;
                            :>> gridRows = 1280;
                            :>> gridColumnLength = 4.00000e-06;
                            :>> gridRowLength = 4.00000e-06;
                            :>> pupilCenterColumn = 639.500;
                            :>> pupilCenterRow = 639.500;
                            :>> wavelength = 1070.00;
                            :>> waistRadius = 0.000500000;
                            :>> initPower = 1.00000e-06;
                            :>> fftSolver = Compute;
                        }
                        part FFSource : GaussianLaserSource[1] {
                            :>> order = 2;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 2;
                            :>> gridColumns = 1280;
                            :>> gridRows = 1280;
                            :>> gridColumnLength = 4.00000e-06;
                            :>> gridRowLength = 4.00000e-06;
                            :>> pupilCenterColumn = 639.500;
                            :>> pupilCenterRow = 639.500;
                            :>> wavelength = 1070.00;
                            :>> waistRadius = 5.00000e-05;
                            :>> initPower = 2.32500e-07;
                            :>> fftSolver = Compute;
                        }
                        part Medium0 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.507597;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1377683369;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium1 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.286253;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 444096818;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium2 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.167097;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 2065555363;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium3 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.100966;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1797996419;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium4 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0631496;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1308002606;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium5 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0408838;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 2036395303;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium6 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0273980;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1029702643;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium7 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0190053;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1742318228;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium8 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0136463;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 886578335;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium9 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0101424;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1809344153;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium10 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00780285;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1825852606;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium11 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00621371;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 771391373;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium12 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00512194;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 702799443;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium13 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00437022;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 399344819;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium14 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00385973;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 748456251;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium15 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00352854;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1988320603;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium16 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00333902;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 2045845448;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium17 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00327061;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 372076351;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium18 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00331606;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 299410577;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium19 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00348018;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 472033709;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium20 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00378064;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 800965039;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium21 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00425123;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1962628281;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium22 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00494822;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1793335693;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium23 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00596168;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1185965689;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium24 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00743488;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1772016065;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium25 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00959764;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1981597103;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium26 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0128245;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1107415750;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium27 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0177379;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 627317189;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium28 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0253952;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 750172397;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium29 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0376345;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1171269086;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium30 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0577308;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1481459771;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium31 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0916677;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1158668804;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part PrimaryNFView0 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00235983;
                            :>> realization = Medium0;
                        }
                        part PrimaryNFView1 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404384;
                            :>> realization = Medium1;
                        }
                        part PrimaryNFView2 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404374;
                            :>> realization = Medium2;
                        }
                        part PrimaryNFView3 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404365;
                            :>> realization = Medium3;
                        }
                        part PrimaryNFView4 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404356;
                            :>> realization = Medium4;
                        }
                        part PrimaryNFView5 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404348;
                            :>> realization = Medium5;
                        }
                        part PrimaryNFView6 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404340;
                            :>> realization = Medium6;
                        }
                        part PrimaryNFView7 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404333;
                            :>> realization = Medium7;
                        }
                        part PrimaryNFView8 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404327;
                            :>> realization = Medium8;
                        }
                        part PrimaryNFView9 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404321;
                            :>> realization = Medium9;
                        }
                        part PrimaryNFView10 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404316;
                            :>> realization = Medium10;
                        }
                        part PrimaryNFView11 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404312;
                            :>> realization = Medium11;
                        }
                        part PrimaryNFView12 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404308;
                            :>> realization = Medium12;
                        }
                        part PrimaryNFView13 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium13;
                        }
                        part PrimaryNFView14 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404302;
                            :>> realization = Medium14;
                        }
                        part PrimaryNFView15 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404300;
                            :>> realization = Medium15;
                        }
                        part PrimaryFFView16 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00205273;
                            :>> realization = Medium16;
                        }
                        part PrimaryFFView17 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium17;
                        }
                        part PrimaryFFView18 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium18;
                        }
                        part PrimaryFFView19 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium19;
                        }
                        part PrimaryFFView20 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404299;
                            :>> realization = Medium20;
                        }
                        part PrimaryFFView21 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404301;
                            :>> realization = Medium21;
                        }
                        part PrimaryFFView22 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium22;
                        }
                        part PrimaryFFView23 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404307;
                            :>> realization = Medium23;
                        }
                        part PrimaryFFView24 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404311;
                            :>> realization = Medium24;
                        }
                        part PrimaryFFView25 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404315;
                            :>> realization = Medium25;
                        }
                        part PrimaryFFView26 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404320;
                            :>> realization = Medium26;
                        }
                        part PrimaryFFView27 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404326;
                            :>> realization = Medium27;
                        }
                        part PrimaryFFView28 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404332;
                            :>> realization = Medium28;
                        }
                        part PrimaryFFView29 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404339;
                            :>> realization = Medium29;
                        }
                        part PrimaryFFView30 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404346;
                            :>> realization = Medium30;
                        }
                        part PrimaryFFView31 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404355;
                            :>> realization = Medium31;
                        }
                        part FFFFView31 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00229978;
                            :>> realization = Medium31;
                        }
                        part FFFFView30 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404355;
                            :>> realization = Medium30;
                        }
                        part FFFFView29 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404346;
                            :>> realization = Medium29;
                        }
                        part FFFFView28 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404339;
                            :>> realization = Medium28;
                        }
                        part FFFFView27 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404332;
                            :>> realization = Medium27;
                        }
                        part FFFFView26 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404326;
                            :>> realization = Medium26;
                        }
                        part FFFFView25 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404320;
                            :>> realization = Medium25;
                        }
                        part FFFFView24 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404315;
                            :>> realization = Medium24;
                        }
                        part FFFFView23 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404311;
                            :>> realization = Medium23;
                        }
                        part FFFFView22 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404307;
                            :>> realization = Medium22;
                        }
                        part FFFFView21 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium21;
                        }
                        part FFFFView20 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404301;
                            :>> realization = Medium20;
                        }
                        part FFFFView19 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404299;
                            :>> realization = Medium19;
                        }
                        part FFFFView18 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium18;
                        }
                        part FFFFView17 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium17;
                        }
                        part FFFFView16 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium16;
                        }
                        part FFNFView15 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00199026;
                            :>> realization = Medium15;
                        }
                        part FFNFView14 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404300;
                            :>> realization = Medium14;
                        }
                        part FFNFView13 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404302;
                            :>> realization = Medium13;
                        }
                        part FFNFView12 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium12;
                        }
                        part FFNFView11 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404308;
                            :>> realization = Medium11;
                        }
                        part FFNFView10 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404312;
                            :>> realization = Medium10;
                        }
                        part FFNFView9 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404316;
                            :>> realization = Medium9;
                        }
                        part FFNFView8 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404321;
                            :>> realization = Medium8;
                        }
                        part FFNFView7 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404327;
                            :>> realization = Medium7;
                        }
                        part FFNFView6 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404333;
                            :>> realization = Medium6;
                        }
                        part FFNFView5 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404340;
                            :>> realization = Medium5;
                        }
                        part FFNFView4 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404348;
                            :>> realization = Medium4;
                        }
                        part FFNFView3 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404356;
                            :>> realization = Medium3;
                        }
                        part FFNFView2 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404365;
                            :>> realization = Medium2;
                        }
                        part FFNFView1 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404374;
                            :>> realization = Medium1;
                        }
                        part FFNFView0 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404384;
                            :>> realization = Medium0;
                        }
                        part FFSurface : FirstOrderMirrorSurface[1] {
                            :>> order = 5;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 5;
                            :>> mirror = "FF";
                            :>> maxHeight_m = 2.00000e-06;
                            :>> settlingTime_s = 0.00000;
                            :>> maxSlew_m_s = 0.00000;
                            :>> basis = Influences;
                            :>> commands = FFController;
                        }
                        part FFFFVolume : FresnelFFTPropagation[1] {
                            :>> order = 6;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 6;
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = FFSource;
                            :>> phasePerturbations = (FFFFView31, FFFFView30, FFFFView29, FFFFView28, FFFFView27, FFFFView26, FFFFView25, FFFFView24, FFFFView23, FFFFView22, FFFFView21, FFFFView20, FFFFView19, FFFFView18, FFFFView17, FFFFView16);
                        }
                        part FFNFVolume : FresnelFFTPropagation[1] {
                            :>> order = 7;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 7;
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = FFFFVolume;
                            :>> phasePerturbations = (FFNFView15, FFNFView14, FFNFView13, FFNFView12, FFNFView11, FFNFView10, FFNFView9, FFNFView8, FFNFView7, FFNFView6, FFNFView5, FFNFView4, FFNFView3, FFNFView2, FFNFView1, FFNFView0);
                        }
                        part PrimaryDM : DeformableMirror[1] {
                            :>> order = 10;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 10;
                            :>> clearAperture_m = 0.00200000;
                            :>> inputField = PrimarySource;
                            :>> surface = FFSurface;
                        }
                        part FFReturnDM : DeformableMirror[1] {
                            :>> order = 10;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 10;
                            :>> clearAperture_m = 0.00200000;
                            :>> inputField = FFNFVolume;
                            :>> surface = FFSurface;
                        }
                        part FFPupil : ThinLens[1] {
                            :>> order = 11;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 11;
                            :>> focalLength = 0.130414;
                            :>> clearAperture = 0.00000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFReturnDM;
                        }
                        part FFWfsPort : BeamSplitterOutput[1] {
                            :>> order = 21;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 21;
                            :>> planeName = "FFPupil";
                            :>> 'port' = "reflected";
                            :>> splitter = FFReceiverSplit;
                        }
                        part FFScorePort : BeamSplitterOutput[1] {
                            :>> order = 21;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 21;
                            :>> planeName = "FFBeaconScore";
                            :>> 'port' = "transmitted";
                            :>> splitter = FFReceiverSplit;
                        }
                        part PrimaryNFVolume : FresnelFFTPropagation[1] {
                            :>> order = 25;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 25;
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryDM;
                            :>> phasePerturbations = (PrimaryNFView0, PrimaryNFView1, PrimaryNFView2, PrimaryNFView3, PrimaryNFView4, PrimaryNFView5, PrimaryNFView6, PrimaryNFView7, PrimaryNFView8, PrimaryNFView9, PrimaryNFView10, PrimaryNFView11, PrimaryNFView12, PrimaryNFView13, PrimaryNFView14, PrimaryNFView15);
                        }
                        part PrimaryFFVolume : FresnelFFTPropagation[1] {
                            :>> order = 26;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 26;
                            :>> planeName = "PrimaryScoringPlane";
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryNFVolume;
                            :>> phasePerturbations = (PrimaryFFView16, PrimaryFFView17, PrimaryFFView18, PrimaryFFView19, PrimaryFFView20, PrimaryFFView21, PrimaryFFView22, PrimaryFFView23, PrimaryFFView24, PrimaryFFView25, PrimaryFFView26, PrimaryFFView27, PrimaryFFView28, PrimaryFFView29, PrimaryFFView30, PrimaryFFView31);
                        }
                        part FFPupilRefinement : FourierGridRefinement[1] {
                            :>> order = 29;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 29;
                            :>> outputColumns = 2560;
                            :>> outputRows = 2560;
                            :>> inputField = FFWfsPort;
                        }
                        part FFArray : LensletArray[1] {
                            :>> order = 30;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 30;
                            :>> geometry = FFLenslets;
                            :>> inputField = FFPupilRefinement;
                        }
                        part FFFocal : ScaledFresnelPropagation[1] {
                            :>> order = 31;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 31;
                            :>> dz = 0.00600000;
                            :>> fftSolver = Compute;
                            :>> inputField = FFArray;
                        }
                        part FFCamera : PhysicalCamera[1] {
                            :>> order = 32;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 32;
                            :>> exposure = 0.00200000;
                            :>> adcBits = 16;
                            :>> samplingMode = "integrated";
                            :>> frameRate = 500.000;
                            :>> fpaColumns = 320;
                            :>> fpaRows = 320;
                            :>> geometryMode = "physical";
                            :>> signalMode = "physical";
                            :>> pixelPitchX = 5.00000e-06;
                            :>> pixelPitchY = 5.00000e-06;
                            :>> detectorCore = FFDetector;
                            :>> propagation = FFFocal;
                        }
                        part FFWfs : ShackHartmannWfs[1] {
                            :>> order = 33;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 33;
                            :>> referencePlane = "FFPupil";
                            :>> calibration = "approved-FF-centroid";
                            :>> biasAdu = 100.000;
                            :>> electronsPerAdu = 152.590;
                            :>> readNoiseElectrons = 1.00000;
                            :>> minimumFluxAdu = 50.0000;
                            :>> referenceX_m = (-0.000480000, -0.000239540, -1.07764e-08, 0.000239529, 0.000480000, -0.000477750, -0.000239524, -3.71664e-08, 0.000239517, 0.000477814, -0.000477774, -0.000239534, -1.03133e-08, 0.000239483, 0.000477853, -0.000477770, -0.000239516, -1.11214e-08, 0.000239475, 0.000477804, -0.000480000, -0.000239527, -2.82169e-08, 0.000239514, 0.000480000);
                            :>> referenceY_m = (-0.000480000, -0.000477762, -0.000477746, -0.000477733, -0.000480000, -0.000239571, -0.000239568, -0.000239530, -0.000239557, -0.000239554, -2.89368e-08, 2.73620e-08, 1.51284e-08, 2.76911e-09, -3.32255e-08, 0.000239563, 0.000239540, 0.000239520, 0.000239548, 0.000239544, 0.000480000, 0.000477781, 0.000477747, 0.000477781, 0.000480000);
                            :>> enabledSubapertures = (0, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 0);
                            :>> camera = FFCamera;
                            :>> geometry = FFLenslets;
                        }
                        part FFEstimate : WeightedLeastSquaresReconstructor[1] {
                            :>> order = 34;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 34;
                            :>> referencePlane = "FFPupil";
                            :>> calibration = "approved-FF-centroid";
                            :>> reconstructionIdentity = "22f784313bb5866dfccceacf7b7b576ed69936d6b6fd0fa12f117b349ddb10f3";
                            :>> regularization = 1.00000e-08;
                            :>> processingLatency_s = 0.00200000;
                            :>> response = (0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, -2.79457, 3025.52, -5725.30, -4132.01, -2900.09, 7844.73, 7815.36, 5655.09, -5838.85, 2354.96, -11365.8, -9412.24, 5877.27, 12598.1, 3092.34, 5.46784, -2953.46, -8408.45, 5957.00, -6084.48, 18332.1, 8078.07, -8036.52, 12881.0, -20410.9, -20686.4, 17110.3, -2348.00, 8.07641, 3059.22, -5829.51, 0.545970, 21.3616, -30.1135, 19.7797, -220.473, -7925.97, 9256.35, 2205.63, -72.5960, -28.2839, -36.3778, 3089.11, 0.798056, 1.26334, -8415.06, 5953.89, -8056.35, 16278.6, 5.85244, 1.50320, 7.93917, -30.4031, -10852.8, 17052.2, -9328.14, 0.0863322, 3022.01, -5721.92, 4111.08, 2888.09, -7812.68, -7772.43, 5603.63, -5823.61, 2416.47, -11290.7, 9298.62, -5886.09, -12612.7, 3085.09, -6.77545, 2933.04, -8416.64, 5928.34, -6072.90, 18320.2, -8010.77, 8014.01, -12868.8, 20352.9, -20657.1, 17042.2, -2312.57, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, -0.612989, 3079.36, -2916.25, -8365.30, -5930.16, 7985.93, 7977.71, 18231.2, 6084.60, -12828.6, -20325.3, -20590.8, -16942.8, -2370.01, 3032.14, -7.99035, -5736.41, -4111.02, 2911.86, 5791.65, 5612.53, 7842.76, -7857.54, -2352.76, -11306.3, -9388.56, -5878.74, 12656.6, -8.47883, 3024.72, -2862.48, -4064.50, -2888.61, 3877.73, 3925.09, -205.365, -85.1172, -2130.82, 1135.67, 5075.49, 5959.20, 2391.53, 3035.88, -11.2286, -2873.82, -4061.75, 2893.40, 67.9456, -211.566, 3889.23, -3908.13, 2136.75, 1137.94, 5006.10, -5940.45, 2382.26, 1.12180, 3024.57, -2897.87, -6.27279, 2.47521, 1.17651, 18.1175, -6052.53, -2004.90, 1204.04, 7901.60, 45.4946, 6.40761, 3.72230, 3020.19, -4.21597, -2.25680, -4100.56, 2904.19, -1881.13, -2185.88, 29.8811, -4.86958, 10.1870, -8.00693, 9838.55, -5982.81, -1015.36, 12.8896, 3033.48, -2858.93, 4067.37, 2886.70, -3884.27, -3922.24, -231.830, -76.2358, -2140.66, 1058.74, -5052.42, -5973.40, -2368.94, 3021.32, 10.0744, 2854.21, -4047.15, 2891.02, 78.6650, -236.593, -3912.94, 3877.08, -2123.11, -1147.21, 5071.30, -5934.69, 2389.95, -10.0358, 3111.63, -2978.81, 8484.67, 5973.26, -8107.85, -8101.89, 18457.8, 6143.93, -12986.4, -20615.0, 20903.8, 17176.6, 2313.88, 3030.94, -6.78888, 5744.45, -4151.05, 2907.51, 5865.90, 5691.48, -7903.53, 7847.63, 2418.36, 11428.2, -9577.33, -5936.74, 12696.3, 0.355892, 3069.61, -1.83838, -8358.13, -5913.61, -2.99067, -39.7649, 16154.4, 7992.21, -13.1702, 34.8218, -10753.8, -16938.0, -9233.63, 3059.73, -10.9802, -5818.06, 17.8018, 13.4328, 7904.59, -276.273, -36.2900, -14.3629, -9209.69, 2173.12, 44.8395, 57.1360, 23.8937, -4.71572, 3002.92, -2.28336, -4073.16, -2886.33, 5.39223, -1.82210, -2162.65, 1881.16, 10.2024, 33.1076, 9820.04, 5917.33, -1004.25, 3035.64, -5.39848, -2915.57, -6.36285, 10.8339, 1981.19, -6110.63, -2.34212, -10.4296, -1192.17, 7886.93, -2.51765, -8.39883, 11.8787, 0.515340, 3027.80, -0.188210, 2.72947, 5.41284, 4.79677, 4.37086, -8019.51, -77.2549, -0.331597, 11.8449, -88.0964, -40.2814, 7.16346, 3043.92, 1.41219, 2.64757, 10.4791, 2.92753, 85.8956, -8056.17, -12.2799, 3.57349, 12.5508, -2.80303, -7.84511, 1.19844, -14.0469, -4.14494, 3027.45, 10.8948, 4106.54, 2906.67, -7.18749, -16.7245, -2191.09, 1884.55, 6.28865, -45.9685, -9962.07, -6008.59, 985.389, 3040.79, 4.39543, 2903.98, 4.72917, 0.439329, 1994.39, -6119.15, -7.68987, 4.06894, 1188.79, -7878.35, -22.2191, 21.7554, 13.0764, -1.27071, 3118.86, 10.4198, 8498.39, 6001.71, -7.53109, 11.3183, 16410.2, 8116.78, -6.13723, 53.2816, 10906.0, 17156.1, 9331.37, 3063.60, 3.51032, 5831.23, 12.2837, -1.84169, 7940.47, -232.074, 25.5754, 10.6518, 9254.98, -2186.13, -33.7229, -20.8905, -6.02306, -3.66430, 3079.20, 2937.40, -8407.32, -5927.57, -8015.74, -8033.51, 18209.1, 6079.40, 12809.5, 20324.8, -20630.3, -16983.6, -2327.15, 3022.54, 0.155048, -5718.02, 4157.63, -2885.93, 5856.07, 5611.33, -7849.96, 7820.81, -2402.15, -11351.1, 9484.20, 5871.51, -12647.4, 4.44564, 3023.66, 2863.14, -4061.76, -2871.01, -3867.26, -3902.63, -239.639, -94.9513, 2132.22, -1142.48, 5094.04, 5930.01, 2395.74, 3025.09, 1.29913, -2875.81, 4072.79, -2880.70, 88.6135, -199.121, -3906.22, 3888.28, 2116.31, 1104.44, -5075.59, 5894.50, -2395.10, 5.92567, 3029.96, 2902.84, 4.34422, -8.13723, 1.36112, 13.3436, -6088.88, -1990.82, -1213.81, -7898.15, -5.94756, -22.5916, 12.1369, 3023.66, 5.27481, 6.13844, 4108.13, -2904.30, -1877.16, -2189.70, -5.37307, 10.8202, -2.59118, -31.9092, -9882.53, 6015.07, 1002.48, -3.42170, 3023.97, 2868.82, 4061.93, 2865.92, 3894.46, 3868.86, -211.652, -99.1515, 2127.99, -1013.14, -5089.48, -5937.78, -2390.77, 3035.79, 0.911534, 2882.84, 4084.28, -2878.15, 106.001, -195.496, 3907.28, -3906.68, -2125.78, -1121.31, -5175.71, 5931.37, -2413.35, -5.58582, 3114.70, 2955.16, 8467.93, 5999.07, 8097.62, 8052.25, 18474.8, 6148.53, 12993.9, 20574.1, 20865.4, 17195.4, 2345.28, 3028.62, -6.75344, 5744.31, 4131.14, -2902.77, 5848.31, 5632.51, 7837.93, -7843.86, 2364.83, 11454.9, 9462.08, 5883.36, -12681.2, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 12.6003, 3028.53, 5714.29, -4130.98, -2902.97, -7819.75, -7791.36, 5626.86, -5849.70, -2400.86, 11312.7, -9365.17, 5831.23, 12625.0, 3091.77, -2.93846, -2938.80, 8411.94, -5945.34, -6090.16, 18311.9, -8009.69, 8026.14, 12880.8, -20364.0, 20609.8, -17012.5, 2344.26, -8.98036, 3042.68, 5778.17, -19.6263, 16.8820, 19.7337, -30.1906, -262.818, -7858.95, -9192.94, -2219.19, -26.0810, 6.38687, 31.5649, 3067.99, 1.33220, -8.35975, 8355.62, -5897.12, -7979.94, 16171.1, -12.8822, 10.4526, 14.5315, 31.2438, 10782.5, -16928.4, 9243.55, 12.2488, 3027.42, 5733.63, 4163.22, 2882.93, 7826.33, 7840.80, 5629.57, -5868.48, -2442.20, 11335.4, 9381.12, -5935.73, -12639.1, 3093.84, 9.53250, 2952.17, 8438.28, -5956.02, -6076.32, 18385.9, 8063.32, -8052.09, -12895.6, 20524.5, 20767.0, -17094.6, 2317.76, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000);
                            :>> basis = Modes;
                            :>> sensor = FFWfs;
                        }
                        part FFMapper : LinearCommandMapper[1] {
                            :>> order = 40;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 40;
                            :>> planes = ("FFPupil");
                            :>> basisIdentities = ("zernike-nm-rms-v1:4:0.00059999999999999995:0:0");
                            :>> calibrations = ("approved-FF-centroid");
                            :>> reconstructionIdentities = ("22f784313bb5866dfccceacf7b7b576ed69936d6b6fd0fa12f117b349ddb10f3");
                            :>> mirrors = ("FF");
                            :>> mirrorBasisIdentities = ("gaussian:4:4:0.00026666666666666668:0.00023333333333333333:0:0");
                            :>> sizes = (16);
                            :>> response = (-0.250920, -0.435747, -0.434605, -0.252158, -0.147063, -0.249183, -0.249309, -0.146075, 0.147980, 0.249169, 0.249600, 0.146538, 0.249256, 0.434199, 0.434151, 0.250369, -0.249507, -0.145984, 0.146992, 0.248671, -0.433320, -0.247891, 0.247699, 0.434521, -0.433453, -0.247784, 0.247827, 0.432691, -0.251930, -0.144745, 0.145655, 0.250927, 0.255549, 0.159787, -0.160187, -0.255399, 0.161151, 0.100713, -0.101097, -0.160767, -0.161001, -0.0996335, 0.100143, 0.159797, -0.255225, -0.160458, 0.160323, 0.254508, 0.0656050, -0.0374789, -0.0372597, 0.0660761, -0.0371700, -0.371347, -0.370818, -0.0372031, -0.0369252, -0.370997, -0.371267, -0.0375370, 0.0661388, -0.0365078, -0.0365745, 0.0659417, 7.79165e-05, -0.216465, -0.217301, -0.000426401, 0.216582, 0.000290443, 0.00173275, 0.216218, 0.216209, -5.85175e-05, 0.00105176, 0.215977, 0.000363529, -0.216008, -0.215673, -0.000953817, -0.0842710, 0.0477251, 0.0474256, -0.0847713, -0.0680326, -0.00816832, -0.00835106, -0.0681808, 0.0677961, 0.00815586, 0.00830604, 0.0680756, 0.0842984, -0.0472867, -0.0470041, 0.0834925, 0.0301034, 0.132022, 0.132149, 0.0302560, 0.0431734, 0.121132, 0.121540, 0.0429145, -0.0432158, -0.121085, -0.120649, -0.0425126, -0.0302491, -0.131664, -0.131637, -0.0299940, 0.0300988, 0.0428101, -0.0431811, -0.0300563, 0.131372, 0.121268, -0.120822, -0.131590, 0.131713, 0.120645, -0.121459, -0.131108, 0.0301785, 0.0425589, -0.0431269, -0.0300827, 0.0836513, 0.0674434, -0.0672371, -0.0836959, -0.0469428, 0.00806391, -0.00849804, 0.0469873, -0.0465464, 0.00836305, -0.00833101, 0.0468990, 0.0840664, 0.0678914, -0.0670383, -0.0837987, 0.000267632, -0.0265492, 0.0260274, -0.000270873, 0.0268317, -0.000169624, 0.000398960, -0.0265391, -0.0268752, 3.32694e-05, 0.000448318, 0.0266889, 7.02210e-05, 0.0267877, -0.0263740, -0.000533511, -0.0500720, -0.0509602, 0.0511234, 0.0502933, -0.0512463, -0.0449612, 0.0444372, 0.0512262, 0.0508848, 0.0443853, -0.0447356, -0.0509284, 0.0501616, 0.0514205, -0.0511592, -0.0502817, -0.0346288, -0.0293145, -0.0292756, -0.0348511, -0.0294116, 0.0911251, 0.0911709, -0.0294232, -0.0297680, 0.0910818, 0.0916692, -0.0290677, -0.0349966, -0.0299492, -0.0290264, -0.0348758, -8.97849e-05, 0.0738821, 0.0741526, 4.73954e-05, -0.0743681, -0.000142109, -0.000190927, -0.0736817, -0.0738467, -0.000328110, 2.13721e-05, -0.0739745, 0.000186477, 0.0737005, 0.0743731, 0.000155539, -0.0649845, 0.00836838, 0.00884514, -0.0650255, 0.00866803, -0.000567492, -0.000144725, 0.00907373, 0.00946309, 0.000147609, 0.000459386, 0.00882023, -0.0645906, 0.00848071, 0.00946635, -0.0645585);
                            :>> reference_m = (1.11046e-11, -1.22999e-11, 3.51718e-12, 6.04219e-13, 3.74429e-13, 3.08153e-12, -2.03444e-12, -2.63257e-12, 9.92759e-12, -6.09495e-12, -1.22729e-12, 2.33748e-12, -3.80118e-13, 4.64601e-12);
                            :>> variances_m2 = (1.64412e-20, 1.74537e-20, 8.68940e-21, 4.99429e-21, 8.44670e-21, 3.98416e-21, 1.54061e-21, 1.69972e-21, 3.52516e-21, 2.69462e-21, 1.00229e-21, 1.16367e-21, 1.10567e-21, 2.91906e-21);
                            :>> regularization = 0.0500000;
                            :>> maxAge_s = 0.0100000;
                            :>> estimators = (FFEstimate);
                        }
                        part FFController : IntegralMirrorController[1] {
                            :>> order = 41;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 41;
                            :>> gain = 0.200000;
                            :>> leak = 0.0100000;
                            :>> commandDelay_s = 0.00400000;
                            :>> maxCommand_m = 2.00000e-06;
                            :>> mapper = FFMapper;
                        }
                        part FFMeasurementAudit : SHMeasurementAudit[1] {
                            :>> order = 42;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 42;
                            :>> camera = FFCamera;
                            :>> sensor = FFWfs;
                        }
                        part FFWavefrontAudit : WavefrontExposureAudit[1] {
                            :>> order = 43;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 43;
                            :>> truthPlane = "FFPupil";
                            :>> nominalPlane = "FFPupil";
                            :>> nominalIdentity = "98f883b852ccb48871af938868d7d33869c8bcd9ca3077932d963c91b20099cc";
                            :>> measurementPlane = "FFPupil";
                            :>> pupilDiameter_m = 0.00120000;
                            :>> basis = Modes;
                            :>> camera = FFCamera;
                            :>> nominalField = FFNominalPupil;
                            :>> reconstructor = FFEstimate;
                            :>> sensor = FFWfs;
                            :>> truthField = FFWfsPort;
                        }
                        part PrimaryScore : NativeFieldMetrics[1] {
                            :>> order = 44;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 44;
                            :>> inputField = PrimaryFFVolume;
                            :>> referenceField = PrimaryNominal;
                        }
                        part FFBeaconScore : NativeFieldMetrics[1] {
                            :>> order = 44;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 44;
                            :>> inputField = FFScorePort;
                            :>> referenceField = FFNominalBeacon;
                        }
                        part PrimaryAcceptance : NativeFieldMetrics[1] {
                            :>> order = 44;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 44;
                            :>> metricWidth_m = 0.00100000;
                            :>> metricHeight_m = 0.00100000;
                            :>> inputField = PrimaryFFVolume;
                            :>> referenceField = PrimaryNominal;
                        }
                        part PrimaryScoreWriter : FieldMetricsWriter[1] {
                            :>> order = 45;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 45;
                            :>> filename = "primary-metrics.csv";
                            :>> metrics = PrimaryScore;
                        }
                        part FFBeaconScoreWriter : FieldMetricsWriter[1] {
                            :>> order = 45;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 45;
                            :>> filename = "ff-beacon-metrics.csv";
                            :>> metrics = FFBeaconScore;
                        }
                        part PrimaryAcceptanceWriter : FieldMetricsWriter[1] {
                            :>> order = 45;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 45;
                            :>> filename = "primary-acceptance.csv";
                            :>> metrics = PrimaryAcceptance;
                        }
                        part FFSurfaceWriter : MirrorSurfaceWriter[1] {
                            :>> order = 46;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 46;
                            :>> filename = "ff-surface.csv";
                            :>> surface = FFSurface;
                        }
                        part FFWavefrontWriter : WavefrontFrameWriter[1] {
                            :>> order = 47;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 47;
                            :>> prefix = "ff";
                            :>> reconstructor = FFEstimate;
                            :>> sensor = FFWfs;
                        }
                        part FFAuditWriter : ExposureAuditWriter[1] {
                            :>> order = 47;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 47;
                            :>> filename = "ff-errors.csv";
                            :>> measurementAudit = FFMeasurementAudit;
                            :>> wavefrontAudit = FFWavefrontAudit;
                        }
                    }
                }
            }
        }
        package UNCORRECTED {
            part AdaptiveOpticsStudy : GlueCore::Executor[1] {
                :>> enableOutput = true;
                :>> threaded = false;
                :>> clevel = "WARN";
                :>> flevel = "INFO";
                :>> seed = 136785556;
                part Bench : GlueCore::System[1] {
                    :>> rate = 500.000;
                    :>> tstart = 0.00000;
                    :>> tstop = 2.04400;
                    part ConfiguredBench : ConfigurationAssembly[1] {
                        doc /* Transparent configuration grouping: the native object order
                           and names remain those of the pinned flat System. Design layout:
                           AdaptiveOpticsStudy::'Optics Layouts'::'Uncorrected Testbed'. */
                        part Compute : FftSolverFftw[1] {
                        }
                        part PrimaryNominal : PinnedNominalFieldSource[1] {
                            :>> order = 1;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 1;
                            :>> planeName = "PrimaryScoringPlane";
                            :>> filename = "nominal/primary-beam-score.bin";
                            :>> fftSolver = Compute;
                        }
                        part PrimarySource : GaussianLaserSource[1] {
                            :>> order = 2;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 2;
                            :>> gridColumns = 1280;
                            :>> gridRows = 1280;
                            :>> gridColumnLength = 4.00000e-06;
                            :>> gridRowLength = 4.00000e-06;
                            :>> pupilCenterColumn = 639.500;
                            :>> pupilCenterRow = 639.500;
                            :>> wavelength = 1070.00;
                            :>> waistRadius = 0.000500000;
                            :>> initPower = 1.00000e-06;
                            :>> fftSolver = Compute;
                        }
                        part Medium0 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.507597;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1377683369;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium1 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.286253;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 444096818;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium2 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.167097;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 2065555363;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium3 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.100966;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1797996419;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium4 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0631496;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1308002606;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium5 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0408838;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 2036395303;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium6 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0273980;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1029702643;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium7 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0190053;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1742318228;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium8 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0136463;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 886578335;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium9 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0101424;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1809344153;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium10 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00780285;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1825852606;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium11 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00621371;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 771391373;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium12 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00512194;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 702799443;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium13 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00437022;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 399344819;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium14 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00385973;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 748456251;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium15 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00352854;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1988320603;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium16 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00333902;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 2045845448;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium17 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00327061;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 372076351;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium18 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00331606;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 299410577;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium19 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00348018;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 472033709;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium20 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00378064;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 800965039;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium21 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00425123;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1962628281;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium22 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00494822;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1793335693;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium23 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00596168;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1185965689;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium24 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00743488;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1772016065;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium25 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.00959764;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1981597103;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium26 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0128245;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1107415750;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium27 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0177379;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 627317189;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium28 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0253952;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 750172397;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium29 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0376345;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1171269086;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium30 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0577308;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1481459771;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part Medium31 : VonKarmanPhaseScreen[1] {
                            :>> order = 3;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 3;
                            :>> domainColumns = 2560;
                            :>> domainRows = 2000;
                            :>> domainColumnLength_m = 4.00000e-06;
                            :>> domainRowLength_m = 4.00000e-06;
                            :>> phaseCoordinateOrigin = "center";
                            :>> r0 = 0.0916677;
                            :>> referenceWavelength = 1070.00;
                            :>> screenHorizontalVelocity = 0.00100000;
                            :>> screenVerticalVelocity = 0.00000;
                            :>> seed = 1158668804;
                            :>> layerDz = 0.00000;
                            :>> fourierSeedMode = "frequencyKeyed";
                            :>> fourierSeedVersion = 1;
                            :>> subharmonicLevels = 12;
                            :>> subharmonicQuadratureOrder = 3;
                            :>> subharmonicCoreCells = 9;
                            :>> L0 = 0.00489898;
                            :>> l0 = 0.000141421;
                            :>> fftSolver = Compute;
                        }
                        part PrimaryNFView0 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00235983;
                            :>> realization = Medium0;
                        }
                        part PrimaryNFView1 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404384;
                            :>> realization = Medium1;
                        }
                        part PrimaryNFView2 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404374;
                            :>> realization = Medium2;
                        }
                        part PrimaryNFView3 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404365;
                            :>> realization = Medium3;
                        }
                        part PrimaryNFView4 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404356;
                            :>> realization = Medium4;
                        }
                        part PrimaryNFView5 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404348;
                            :>> realization = Medium5;
                        }
                        part PrimaryNFView6 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404340;
                            :>> realization = Medium6;
                        }
                        part PrimaryNFView7 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404333;
                            :>> realization = Medium7;
                        }
                        part PrimaryNFView8 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404327;
                            :>> realization = Medium8;
                        }
                        part PrimaryNFView9 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404321;
                            :>> realization = Medium9;
                        }
                        part PrimaryNFView10 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404316;
                            :>> realization = Medium10;
                        }
                        part PrimaryNFView11 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404312;
                            :>> realization = Medium11;
                        }
                        part PrimaryNFView12 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404308;
                            :>> realization = Medium12;
                        }
                        part PrimaryNFView13 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium13;
                        }
                        part PrimaryNFView14 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404302;
                            :>> realization = Medium14;
                        }
                        part PrimaryNFView15 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404300;
                            :>> realization = Medium15;
                        }
                        part PrimaryFFView16 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00205273;
                            :>> realization = Medium16;
                        }
                        part PrimaryFFView17 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium17;
                        }
                        part PrimaryFFView18 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium18;
                        }
                        part PrimaryFFView19 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404298;
                            :>> realization = Medium19;
                        }
                        part PrimaryFFView20 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404299;
                            :>> realization = Medium20;
                        }
                        part PrimaryFFView21 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404301;
                            :>> realization = Medium21;
                        }
                        part PrimaryFFView22 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404304;
                            :>> realization = Medium22;
                        }
                        part PrimaryFFView23 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404307;
                            :>> realization = Medium23;
                        }
                        part PrimaryFFView24 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404311;
                            :>> realization = Medium24;
                        }
                        part PrimaryFFView25 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404315;
                            :>> realization = Medium25;
                        }
                        part PrimaryFFView26 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404320;
                            :>> realization = Medium26;
                        }
                        part PrimaryFFView27 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404326;
                            :>> realization = Medium27;
                        }
                        part PrimaryFFView28 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404332;
                            :>> realization = Medium28;
                        }
                        part PrimaryFFView29 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404339;
                            :>> realization = Medium29;
                        }
                        part PrimaryFFView30 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404346;
                            :>> realization = Medium30;
                        }
                        part PrimaryFFView31 : PhaseScreenView[1] {
                            :>> order = 4;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 4;
                            :>> firstColumn = 1120;
                            :>> firstRow = 360;
                            :>> layerDz = 0.00404355;
                            :>> realization = Medium31;
                        }
                        part PrimaryNFVolume : FresnelFFTPropagation[1] {
                            :>> order = 25;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 25;
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimarySource;
                            :>> phasePerturbations = (PrimaryNFView0, PrimaryNFView1, PrimaryNFView2, PrimaryNFView3, PrimaryNFView4, PrimaryNFView5, PrimaryNFView6, PrimaryNFView7, PrimaryNFView8, PrimaryNFView9, PrimaryNFView10, PrimaryNFView11, PrimaryNFView12, PrimaryNFView13, PrimaryNFView14, PrimaryNFView15);
                        }
                        part PrimaryFFVolume : FresnelFFTPropagation[1] {
                            :>> order = 26;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 26;
                            :>> planeName = "PrimaryScoringPlane";
                            :>> dz = 0.0650000;
                            :>> bandlimit = 1.00000;
                            :>> padFactor = 1;
                            :>> fftSolver = Compute;
                            :>> inputField = PrimaryNFVolume;
                            :>> phasePerturbations = (PrimaryFFView16, PrimaryFFView17, PrimaryFFView18, PrimaryFFView19, PrimaryFFView20, PrimaryFFView21, PrimaryFFView22, PrimaryFFView23, PrimaryFFView24, PrimaryFFView25, PrimaryFFView26, PrimaryFFView27, PrimaryFFView28, PrimaryFFView29, PrimaryFFView30, PrimaryFFView31);
                        }
                        part PrimaryScore : NativeFieldMetrics[1] {
                            :>> order = 44;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 44;
                            :>> inputField = PrimaryFFVolume;
                            :>> referenceField = PrimaryNominal;
                        }
                        part PrimaryAcceptance : NativeFieldMetrics[1] {
                            :>> order = 44;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 44;
                            :>> metricWidth_m = 0.00100000;
                            :>> metricHeight_m = 0.00100000;
                            :>> inputField = PrimaryFFVolume;
                            :>> referenceField = PrimaryNominal;
                        }
                        part PrimaryScoreWriter : FieldMetricsWriter[1] {
                            :>> order = 45;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 45;
                            :>> filename = "primary-metrics.csv";
                            :>> metrics = PrimaryScore;
                        }
                        part PrimaryAcceptanceWriter : FieldMetricsWriter[1] {
                            :>> order = 45;
                            :>> rate = 500.000;
                            :>> tstart = 0.00000;
                            :>> initOrder = 45;
                            :>> filename = "primary-acceptance.csv";
                            :>> metrics = PrimaryAcceptance;
                        }
                    }
                }
            }
        }
    }
}
