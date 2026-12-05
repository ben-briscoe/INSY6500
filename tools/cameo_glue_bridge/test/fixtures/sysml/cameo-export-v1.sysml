package AOStudy {
    doc
    /* Civilian laboratory/communications adaptive-optics testbed.
     * The model describes physical components, connections and experiment intent.
     * Glue inputs, CUDA arrays and scheduler implementation are adapter concerns.
     * Separate optical channels may occupy the same physical path. The present
     * simulator assumes ideal separation at the WFSs; it does not model the
     * illumination launch, scattering return, polarization or optical cross-talk.
     */
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    package AOComponents {
        item def OpticalSignal {
            attribute wavelength : LengthValue;
            attribute channelIdentifier : String;
        }
        item def SensorMeasurement {
            attribute acquisitionTime : DurationValue;
            attribute measurementIdentifier : String;
            attribute slopes : Real [*];
        }
        item def WavefrontEstimate {
            attribute acquisitionTime : DurationValue;
            attribute coefficients : LengthValue [*];
            attribute reconstructionIdentifier : String;
        }
        item def MirrorCommand {
            attribute mirrorIdentifier : String;
            attribute applyTime : DurationValue;
            attribute surfaceCoefficients : LengthValue [*];
        }
        port def OpticalPort {
            out item light : OpticalSignal;
        }
        port def MeasurementPort {
            out item measurement : SensorMeasurement;
        }
        port def EstimatePort {
            out item estimate : WavefrontEstimate;
        }
        port def CommandPort {
            out item command : MirrorCommand;
        }
        part def OpticalSource {
            attribute wavelength : LengthValue;
            attribute opticalPower : PowerValue;
            port output : OpticalPort;
        }
        part def GaussianSource :> OpticalSource {
            attribute waistRadius : LengthValue;
        }
        part def OpticalElement {
            port input : ~OpticalPort;
            port output : OpticalPort;
        }
        part def PropagationSegment :> OpticalElement {
            attribute distance : LengthValue;
        }
        part def Lens :> OpticalElement {
            attribute focalLength : LengthValue;
            attribute clearAperture : LengthValue;
        }
        part def BeamSplitter {
            port input : ~OpticalPort;
            port transmitted : OpticalPort;
            port reflected : OpticalPort;
            attribute transmittedPowerFraction : Real;
        }
        part def OpticalRelay :> OpticalElement {
            attribute magnification : Real;
            attribute objectConjugate : LengthValue;
            attribute imageConjugate : LengthValue;
        }
        part def PhaseCorrector :> OpticalElement {
            port commandInput : ~CommandPort;
            attribute clearAperture : LengthValue;
            attribute conjugateRange : LengthValue;
        }
        part def DeformableMirror :> PhaseCorrector {
            doc
            /* One physical surface is shared by every optical pass.
             * A flat command removes applied phase, not aperture clipping.
             */
            attribute actuatorColumns : Integer;
            attribute actuatorRows : Integer;
            attribute actuatorPitch : LengthValue;
            attribute maximumSurfaceTravel : LengthValue;
            attribute settlingTime : DurationValue;
            port returnInput : ~OpticalPort [0..*];
            port returnOutput : OpticalPort [0..*];
        }
        part def TurbulentLayer :> OpticalElement {
            attribute rangeFromExit : LengthValue;
            attribute thickness : LengthValue;
            attribute strengthFraction : Real;
            attribute innerScale : LengthValue;
            attribute outerScale : LengthValue;
            attribute transverseSpeed : SpeedValue;
        }
        part def TurbulencePath :> OpticalElement {
            doc
            /* All channels reference this same physical atmosphere.
             * Each channel crosses the layers lying in its path. The layer
             * multiplicity is independent of the number of sensors or mirrors.
             */
            attribute pathLength : LengthValue;
            attribute friedParameter : LengthValue;
            attribute profileCenterFraction : Real;
            attribute profileWidthFraction : Real;
            attribute advectionSpeed : SpeedValue;
            part layers : TurbulentLayer [0..*];
            port returnInput : ~OpticalPort [0..*];
            port returnOutput : OpticalPort [0..*];
        }
        part def Beacon :> GaussianSource {
            attribute rangeFromExit : LengthValue;
        }
        part def ReturnChannel {
            doc
            /* A routing abstraction for the selected beacon return.
             * References preserve shared atmosphere and surface identity.
             * Ideal channel isolation is an explicit current assumption.
             */
            attribute idealChannelIsolation : Boolean;
            attribute beaconRange : LengthValue;
            ref part atmosphere : TurbulencePath;
            ref part mirrors : DeformableMirror [0..*];
            port input : ~OpticalPort;
            port output : OpticalPort;
        }
        part def WavefrontSensor {
            port opticalInput : ~OpticalPort;
            port measurementOutput : MeasurementPort;
            attribute sensingRate : FrequencyValue;
            attribute exposure : DurationValue;
            attribute pupilDiameter : LengthValue;
        }
        part def ShackHartmannSensor :> WavefrontSensor {
            attribute lensletColumns : Integer;
            attribute lensletRows : Integer;
            attribute lensletPitch : LengthValue;
            attribute lensletFocalLength : LengthValue;
        }
        part def Reconstructor {
            port measurementInput : ~MeasurementPort;
            port estimateOutput : EstimatePort;
            attribute processingDelay : DurationValue;
        }
        part def LeastSquaresReconstructor :> Reconstructor {
            attribute reconstructedModeCount : Integer;
        }
        part def Controller {
            port estimates : ~EstimatePort [1..*];
            port commands : CommandPort [1..*];
            attribute gain : Real;
            attribute updateRate : FrequencyValue;
            attribute commandDelay : DurationValue;
        }
        part def Camera {
            port opticalInput : ~OpticalPort;
            attribute pixelPitch : LengthValue;
            attribute exposure : DurationValue;
        }
        part def PowerMeter {
            port opticalInput : ~OpticalPort;
            attribute measurementApertureDiameter : LengthValue;
        }
        part def PrimaryBeamEvaluation {
            doc
            /* Primary-beam spot and captured fraction are the study KPIs.
             * Beacon WFE and measurement/reconstruction errors are diagnostics.
             * The observer does not feed truth into the control loop.
             */
            port opticalInput : ~OpticalPort;
            attribute rangeFromExit : LengthValue;
            attribute captureApertureDiameter : LengthValue;
            attribute scoringStart : DurationValue;
            attribute scoringDuration : DurationValue;
            part inputCollimator : Lens;
            part focusingLens : Lens;
            part detectorSplit : BeamSplitter;
            part cameraPropagation : PropagationSegment;
            part meterPropagation : PropagationSegment;
            part camera : Camera;
            part powerMeter : PowerMeter;
            connect opticalInput to inputCollimator.input;
            connect inputCollimator.output to focusingLens.input;
            connect focusingLens.output to detectorSplit.input;
            connect detectorSplit.transmitted to cameraPropagation.input;
            connect detectorSplit.reflected to meterPropagation.input;
            connect cameraPropagation.output to camera.opticalInput;
            connect meterPropagation.output to powerMeter.opticalInput;
        }
    }
    package AOBench {
        private import AOComponents::*;
        part def Bench {
            part primarySource : GaussianSource;
            part atmosphere : TurbulencePath;
            part primaryEvaluation : PrimaryBeamEvaluation;
        }
        part def UncorrectedBench :> Bench {
            doc
            /* No beacon-driven correction. Match environmental realization,
             * source, evaluation and declared optical losses to corrected cases.
             */
            part launchLens : Lens;
            connect primarySource.output to launchLens.input;
            connect launchLens.output to atmosphere.input;
            connect atmosphere.output to primaryEvaluation.opticalInput;
        }
        part def SingleConjugateBench :> Bench {
            doc
            /* Intended independent SCAO baseline: one far beacon, one WFS,
             * one controller and one mirror with the same per-mirror capability.
             * Its optical prescription/conjugacy must be explicitly configured.
             * The earlier two-WFS/one-active-DM pilot is not this configuration.
             */
            part mirror : DeformableMirror;
            part launchLens : Lens;
            part farBeacon : Beacon;
            part farReturn : ReturnChannel;
            part farWfs : ShackHartmannSensor;
            part farReconstructor : LeastSquaresReconstructor;
            part controller : Controller;
            connect primarySource.output to mirror.input;
            connect mirror.output to launchLens.input;
            connect launchLens.output to atmosphere.input;
            connect atmosphere.output to primaryEvaluation.opticalInput;
            connect farBeacon.output to farReturn.input;
            connect farReturn.output to farWfs.opticalInput;
            connect farWfs.measurementOutput to farReconstructor.measurementInput;
            connect farReconstructor.estimateOutput to controller.estimates;
            connect controller.commands to mirror.commandInput;
            bind farReturn.atmosphere = atmosphere;
            bind farReturn.mirrors = mirror;
        }
        part def MultiConjugateBench :> Bench {
            doc
            /* Primary outward path: source, far-conjugate DM, relay,
             * near-conjugate DM, launch optics, common atmosphere, evaluation.
             * The far WFS return encounters both surfaces. The near WFS is
             * picked off after the near surface, before the far surface.
             */
            part farMirror : DeformableMirror;
            part entranceSplit : BeamSplitter;
            part sourceConditioner : Lens;
            part conjugateRelay : OpticalRelay;
            part nearMirror : DeformableMirror;
            part launchLens : Lens;
            part nearBeacon : Beacon;
            part farBeacon : Beacon;
            part nearReturn : ReturnChannel;
            part farReturn : ReturnChannel {
                ref part :>> mirrors = (farMirror, nearMirror);
            }
            part nearWfs : ShackHartmannSensor;
            part farWfs : ShackHartmannSensor;
            part nearReconstructor : LeastSquaresReconstructor;
            part farReconstructor : LeastSquaresReconstructor;
            part controller : Controller;
            connect primarySource.output to entranceSplit.input;
            connect entranceSplit.transmitted to sourceConditioner.input;
            connect sourceConditioner.output to farMirror.input;
            connect farMirror.output to conjugateRelay.input;
            connect conjugateRelay.output to nearMirror.input;
            connect nearMirror.output to launchLens.input;
            connect launchLens.output to atmosphere.input;
            connect atmosphere.output to primaryEvaluation.opticalInput;
            connect nearBeacon.output to nearReturn.input;
            connect farBeacon.output to farReturn.input;
            connect nearReturn.output to nearWfs.opticalInput;
            connect farReturn.output to farWfs.opticalInput;
            connect nearWfs.measurementOutput to nearReconstructor.measurementInput;
            connect farWfs.measurementOutput to farReconstructor.measurementInput;
            connect nearReconstructor.estimateOutput to controller.estimates;
            connect farReconstructor.estimateOutput to controller.estimates;
            connect controller.commands to nearMirror.commandInput;
            connect controller.commands to farMirror.commandInput;
            bind nearReturn.atmosphere = atmosphere;
            bind farReturn.atmosphere = atmosphere;
            bind nearReturn.mirrors = nearMirror;
        }
        part pilotBench : MultiConjugateBench {
            doc
            /* Fixed hardware values of the completed compact native pilot,
             * with representative nominal environment/controller values.
             * These nominal values are not an assertion of an acquired trial.
             * This is a model instance, not a claim of hardware validation or
             * automatic qualification of a redesigned SCAO optical system.
             */
            part :>> primarySource {
                :>> wavelength = 1070 [nm];
                :>> opticalPower = 1.0E-6 [W];
                :>> waistRadius = 5.0E-4 [m];
            }
            part :>> atmosphere {
                :>> pathLength = 0.13 [m];
                :>> friedParameter = 0.0024 [m];
                :>> profileCenterFraction = 0.665;
                :>> profileWidthFraction = 0.185;
                :>> advectionSpeed = 0.002 [m / s];
            }
            part :>> nearMirror {
                :>> conjugateRange = 0.1 [m];
                :>> clearAperture = 0.002 [m];
                :>> actuatorColumns = 4;
                :>> actuatorRows = 4;
                :>> actuatorPitch = 2.666666666666667E-4 [m];
                :>> maximumSurfaceTravel = 2.0E-6 [m];
                :>> settlingTime = 0 [s];
            }
            part :>> farMirror {
                :>> conjugateRange = 0.125 [m];
                :>> clearAperture = 0.002 [m];
                :>> actuatorColumns = 4;
                :>> actuatorRows = 4;
                :>> actuatorPitch = 2.666666666666667E-4 [m];
                :>> maximumSurfaceTravel = 2.0E-6 [m];
                :>> settlingTime = 0 [s];
            }
            part :>> launchLens {
                :>> focalLength = 0.05 [m];
                :>> clearAperture = 0.002 [m];
            }
            part :>> entranceSplit {
                :>> transmittedPowerFraction = 0.98;
            }
            part :>> sourceConditioner {
                :>> focalLength = 0.01818181818181818 [m];
            }
            part :>> nearBeacon {
                :>> rangeFromExit = 0.105 [m];
                :>> wavelength = 1070 [nm];
                :>> opticalPower = 1.0E-6 [W];
                :>> waistRadius = 5.0E-4 [m];
            }
            part :>> farBeacon {
                :>> rangeFromExit = 0.13 [m];
                :>> wavelength = 1070 [nm];
                :>> opticalPower = 1.0E-6 [W];
                :>> waistRadius = 5.0E-4 [m];
            }
            part :>> nearReturn {
                :>> idealChannelIsolation = true;
                :>> beaconRange = 0.105 [m];
            }
            part :>> farReturn {
                :>> idealChannelIsolation = true;
                :>> beaconRange = 0.13 [m];
            }
            part :>> nearWfs {
                :>> lensletColumns = 5;
                :>> lensletRows = 5;
                :>> lensletPitch = 2.4E-4 [m];
                :>> lensletFocalLength = 0.006 [m];
                :>> pupilDiameter = 0.0012 [m];
                :>> sensingRate = 1000 [Hz];
                :>> exposure = 5.0E-4 [s];
            }
            part :>> farWfs {
                :>> lensletColumns = 5;
                :>> lensletRows = 5;
                :>> lensletPitch = 2.4E-4 [m];
                :>> lensletFocalLength = 0.006 [m];
                :>> pupilDiameter = 0.0012 [m];
                :>> sensingRate = 1000 [Hz];
                :>> exposure = 5.0E-4 [s];
            }
            part :>> nearReconstructor {
                :>> reconstructedModeCount = 14;
            }
            part :>> farReconstructor {
                :>> reconstructedModeCount = 14;
            }
            part :>> controller {
                :>> gain = 0.2;
                :>> updateRate = 4000 [Hz];
                :>> commandDelay = 0.001 [s];
            }
            part :>> primaryEvaluation {
                :>> rangeFromExit = 0.13 [m];
                :>> captureApertureDiameter = 1.0E-4 [m];
                :>> scoringStart = 0.04 [s];
                :>> scoringDuration = 0.04 [s];
                part :>> focusingLens {
                    :>> focalLength = 0.05 [m];
                }
                part :>> detectorSplit {
                    :>> transmittedPowerFraction = 0.5;
                }
                part :>> cameraPropagation {
                    :>> distance = 0.05 [m];
                }
                part :>> meterPropagation {
                    :>> distance = 0.05 [m];
                }
                part :>> powerMeter {
                    :>> measurementApertureDiameter = 1.0E-4 [m];
                }
            }
        }
    }
    package AOExperiments {
        private import AOBench::*;
        attribute def ParameterRange {
            attribute parameterName : String;
            attribute targetPath : String;
            attribute unit : String;
            attribute minimum : Real;
            attribute maximum : Real;
            attribute scale : String;
        }
        part def ExperimentStudy {
            doc
            /* Model-owned study intent exported to an external orchestrator.
             * Sampling generation and native simulation do not execute in Cameo.
             * Sample count denotes environmental settings; realizations and
             * correction modes are distinct factors, not independent rows.
             */
            attribute modelSchemaVersion : String;
            attribute samplingMethod : String;
            attribute samplingSeed : Integer;
            attribute sampleCount : Integer;
            attribute realizationsPerSample : Integer;
            attribute correctionModes : String [*];
            attribute primaryMetrics : String [*];
            attribute friedParameterRange : ParameterRange;
            attribute profileCenterRange : ParameterRange;
            attribute profileWidthRange : ParameterRange;
            attribute advectionSpeedRange : ParameterRange;
            attribute controllerGainRange : ParameterRange;
            attribute commandDelayRange : ParameterRange;
            ref part testbed : Bench;
        }
        part mainStudy : ExperimentStudy {
            doc
            /* Tooling smoke-study declaration, not a production sampling
             * decision or a validated operating envelope. The current backend's
             * legacy single mode must not silently stand in for the separate
             * single-far-WFS SCAO architecture defined in this model.
             */
            :>> modelSchemaVersion = "1";
            :>> samplingMethod = "scrambled_sobol";
            :>> samplingSeed = 20261108;
            :>> sampleCount = 4;
            :>> realizationsPerSample = 2;
            :>> correctionModes = ("none", "scao", "mcao");
            :>> primaryMetrics = ("primary_axis_rms_radius_m", "primary_captured_fraction");
            attribute :>> friedParameterRange {
                :>> parameterName = "r0_m";
                :>> targetPath = "atmosphere.friedParameter";
                :>> unit = "m";
                :>> minimum = 0.0016;
                :>> maximum = 0.0032;
                :>> scale = "log";
            }
            attribute :>> profileCenterRange {
                :>> parameterName = "profile_center";
                :>> targetPath = "atmosphere.profileCenterFraction";
                :>> unit = "1";
                :>> minimum = 0.55;
                :>> maximum = 0.78;
                :>> scale = "linear";
            }
            attribute :>> profileWidthRange {
                :>> parameterName = "profile_width";
                :>> targetPath = "atmosphere.profileWidthFraction";
                :>> unit = "1";
                :>> minimum = 0.12;
                :>> maximum = 0.25;
                :>> scale = "linear";
            }
            attribute :>> advectionSpeedRange {
                :>> parameterName = "wind_speed_m_s";
                :>> targetPath = "atmosphere.advectionSpeed";
                :>> unit = "m/s";
                :>> minimum = 0.001;
                :>> maximum = 0.004;
                :>> scale = "log";
            }
            attribute :>> controllerGainRange {
                :>> parameterName = "controller_gain";
                :>> targetPath = "controller.gain";
                :>> unit = "1";
                :>> minimum = 0.1;
                :>> maximum = 0.3;
                :>> scale = "linear";
            }
            attribute :>> commandDelayRange {
                :>> parameterName = "command_delay_s";
                :>> targetPath = "controller.commandDelay";
                :>> unit = "s";
                :>> minimum = 5.0E-4;
                :>> maximum = 0.0015;
                :>> scale = "linear";
            }
            bind testbed = pilotBench;
        }
        part toolingProofStudy : ExperimentStudy {
            doc
            /* Separate bounded integration proof: one environmental setting,
             * one realization, and the uncorrected/MCAO backend configurations.
             * It does not replace mainStudy or narrow the research comparison.
             * The separate SCAO architecture still needs its explicit backend.
             */
            :>> modelSchemaVersion = "1";
            :>> samplingMethod = "scrambled_sobol";
            :>> samplingSeed = 20261108;
            :>> sampleCount = 1;
            :>> realizationsPerSample = 1;
            :>> correctionModes = ("none", "mcao");
            :>> primaryMetrics = ("primary_axis_rms_radius_m", "primary_captured_fraction");
            attribute :>> friedParameterRange {
                :>> parameterName = "r0_m";
                :>> targetPath = "atmosphere.friedParameter";
                :>> unit = "m";
                :>> minimum = 0.0016;
                :>> maximum = 0.0032;
                :>> scale = "log";
            }
            attribute :>> profileCenterRange {
                :>> parameterName = "profile_center";
                :>> targetPath = "atmosphere.profileCenterFraction";
                :>> unit = "1";
                :>> minimum = 0.55;
                :>> maximum = 0.78;
                :>> scale = "linear";
            }
            attribute :>> profileWidthRange {
                :>> parameterName = "profile_width";
                :>> targetPath = "atmosphere.profileWidthFraction";
                :>> unit = "1";
                :>> minimum = 0.12;
                :>> maximum = 0.25;
                :>> scale = "linear";
            }
            attribute :>> advectionSpeedRange {
                :>> parameterName = "wind_speed_m_s";
                :>> targetPath = "atmosphere.advectionSpeed";
                :>> unit = "m/s";
                :>> minimum = 0.001;
                :>> maximum = 0.004;
                :>> scale = "log";
            }
            attribute :>> controllerGainRange {
                :>> parameterName = "controller_gain";
                :>> targetPath = "controller.gain";
                :>> unit = "1";
                :>> minimum = 0.1;
                :>> maximum = 0.3;
                :>> scale = "linear";
            }
            attribute :>> commandDelayRange {
                :>> parameterName = "command_delay_s";
                :>> targetPath = "controller.commandDelay";
                :>> unit = "s";
                :>> minimum = 5.0E-4;
                :>> maximum = 0.0015;
                :>> scale = "linear";
            }
            bind testbed = pilotBench;
        }
        attribute def PrimaryScore {
            attribute axisRmsRadius : LengthValue;
            attribute centroidRmsRadius : LengthValue;
            attribute capturedPowerFraction : Real;
            attribute metricValid : Boolean;
        }
        analysis def PrimaryBeamAssessment {
            subject testbed : Bench;
            return score : PrimaryScore;
        }
        action def CampaignExecution {
            doc
            /* The external campaign continues after Cameo closes.
             * Stage-out is verified before deleting owned scratch outputs.
             * Reconnection queries campaign identity instead of resubmitting.
             */
            first start;
            then action exportStudy;
            then action validateAndFreezeManifest;
            then action createMatchedSamples;
            then action submitScheduledJobs;
            then action executeNativeTrials;
            then action verifyAndArchiveResults;
            then action collectPrimaryScores;
            then action reconnectAndReview;
            then done;
        }
    }
}
