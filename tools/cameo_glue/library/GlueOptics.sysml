package glueoptics {
    doc /* Source-aligned reusable public component contracts. Generated authoring working copy; the final reorganized native public export remains to be captured. No existing native model, ID or saved view is replaced by this file. */
    private import ScalarValues::*;
    private import GlueCore::*;
    package glue_optics {
        package api {
            abstract part def BenchApi {
                doc /* Native glue::optics::api::Bench; src/glue/optics/api/Bench.hpp. Implementation-independent contract for a recomposable optical bench. Raw API; no native factory instance is created. */
                action Rebuild { doc /* Native signature: void Rebuild(). Declaration only. */ }
                action GetBench { doc /* Native signature: const glue::optics::system::Bench& GetBench(). Declaration only. */ }
            }
            abstract part def BenchComponentApi {
                doc /* Native glue::optics::api::BenchComponent; src/glue/optics/api/BenchComponent.hpp. Interface for a component that contributes placed optics to a bench. Raw API; no native factory instance is created. */
                action AppendElements { doc /* Native signature: void AppendElements( glue::optics::system::Bench& bench ). Declaration only. */ }
            }
            abstract part def DetectorReadoutApi {
                doc /* Native glue::optics::api::DetectorReadout; src/glue/optics/api/DetectorReadout.hpp. Read-only interface to a calibrated continuous detector measurement. Raw API; no native factory instance is created. */
                action GetReadout { doc /* Native signature: glue::optics::runtime::DetectorReadout GetReadout(). Declaration only. */ }
            }
            abstract part def FieldSourceApi :> glueoptics::glue_optics::api::SourceApi, glueoptics::glue_optics::api::PupilSampledSourceApi {
                doc /* Native glue::optics::api::FieldSource; src/glue/optics/api/FieldSource.hpp. Source contract supporting relative optical field-angle evaluation. Raw API; no native factory instance is created. */
                action BuildBeamAtField { doc /* Native signature: std::shared_ptr<glue::optics::runtime::Beam> BuildBeamAtField( const glue::optics::Vector2d& fieldAngles_deg , const PupilSampling& sampling ). Declaration only. */ }
                action GetFieldCoordinateState { doc /* Native signature: std::optional<FieldCoordinateState> GetFieldCoordinateState(). Declaration only. */ }
                action GetConfiguredLineOfSightInFieldFrame { doc /* Native signature: std::optional<glue::optics::Vector3d> GetConfiguredLineOfSightInFieldFrame(). Declaration only. */ }
            }
            abstract part def ImageFormationApi {
                doc /* Native glue::optics::api::ImageFormation; src/glue/optics/api/ImageFormation.hpp. Read-only interface to ray-derived optical image-formation state. Raw API; no native factory instance is created. */
                action GetImageFormationState { doc /* Native signature: glue::optics::runtime::ImageFormationState GetImageFormationState(). Declaration only. */ }
            }
            abstract part def OpticElementApi :> glueoptics::glue_optics::api::BenchComponentApi {
                doc /* Native glue::optics::api::OpticElement; src/glue/optics/api/OpticElement.hpp. Implementation-independent contract for a single native optical element. Raw API; no native factory instance is created. */
                action BuildElement { doc /* Native signature: glue::optics::system::ElementInstance BuildElement(). Declaration only. */ }
            }
            abstract part def OpticalResponseProviderApi {
                doc /* Native glue::optics::api::OpticalResponseProvider; src/glue/optics/api/OpticalResponseProvider.hpp. Implementation-independent source of a native optical response. Raw API; no native factory instance is created. */
                action BuildResponse { doc /* Native signature: glue::optics::responses::OpticalResponsePtr BuildResponse(). Declaration only. */ }
            }
            abstract part def PreviewSourceApi {
                doc /* Native glue::optics::api::PreviewSource; src/glue/optics/api/PreviewSource.hpp. Optional bounded source visualization without constructing the configured ray bundle. Raw API; no native factory instance is created. */
                action BuildPreviewBeam { doc /* Native signature: std::shared_ptr<glue::optics::runtime::Beam> BuildPreviewBeam(). Declaration only. */ }
            }
            abstract part def PupilSampledSourceApi {
                doc /* Native glue::optics::api::PupilSampledSource; src/glue/optics/api/PupilSampledSource.hpp. Optional source capability for analysis-selected entrance-pupil sampling. Raw API; no native factory instance is created. */
                action BuildBeamWithPupilSampling { doc /* Native signature: std::shared_ptr<glue::optics::runtime::Beam> BuildBeamWithPupilSampling( const PupilSampling& sampling ). Declaration only. */ }
                action GetPupilSampling { doc /* Native signature: PupilSampling GetPupilSampling(). Declaration only. */ }
            }
            abstract part def SourceApi {
                doc /* Native glue::optics::api::Source; src/glue/optics/api/Source.hpp. Implementation-independent contract for native runtime beam sources. Raw API; no native factory instance is created. */
                action GetInstanceName { doc /* Native signature: std::string GetInstanceName(). Declaration only. */ }
                action BuildBeam { doc /* Native signature: std::shared_ptr<glue::optics::runtime::Beam> BuildBeam(). Declaration only. */ }
                action GetIgnoreOptics { doc /* Native signature: const std::vector<std::string>& GetIgnoreOptics(). Declaration only. */ }
            }
            abstract part def SpatialStateProviderApi {
                doc /* Native glue::optics::api::SpatialStateProvider; src/glue/optics/api/SpatialStateProvider.hpp. Dependency-neutral contract for platform, track, or fixture pose state. Raw API; no native factory instance is created. */
                action GetSpatialState { doc /* Native signature: SpatialState GetSpatialState(). Declaration only. */ }
            }
            abstract part def TraceResultsApi {
                doc /* Native glue::optics::api::TraceResults; src/glue/optics/api/TraceResults.hpp. Read-only interface to the current results of an optical trace. Raw API; no native factory instance is created. */
                action HasResults { doc /* Native signature: bool HasResults(). Declaration only. */ }
                action GetTracer { doc /* Native signature: const glue::optics::runtime::Tracer& GetTracer(). Declaration only. */ }
                action GetBench { doc /* Native signature: const glue::optics::system::Bench& GetBench(). Declaration only. */ }
                action SummarizeSensor { doc /* Native signature: glue::optics::runtime::SensorSummary SummarizeSensor( const std::string& sensorName , const std::string& sourceName ). Declaration only. */ }
            }
            abstract part def TrackProviderApi {
                doc /* Native glue::optics::api::TrackProvider; src/glue/optics/api/TrackProvider.hpp. Dependency-neutral source of measured target-track states. Raw API; no native factory instance is created. */
                action FindTrackState { doc /* Native signature: std::optional<SpatialState> FindTrackState( ::glue::UniqueID trackId ). Declaration only. */ }
                action GetTrackPictureTime_s { doc /* Native signature: double GetTrackPictureTime_s(). Declaration only. */ }
            }
            abstract part def TrackingReadoutApi {
                doc /* Native glue::optics::api::TrackingReadout; src/glue/optics/api/TrackingReadout.hpp. Readout contract for synchronized selected-track telemetry. Raw API; no native factory instance is created. */
                action GetTrackingState { doc /* Native signature: TrackingState GetTrackingState( double currentTime_s ). Declaration only. */ }
            }
            abstract part def GaussianEmissionSourceApi {
                doc /* Native glue::optics::api::GaussianEmissionSource; src/glue/optics/api/GaussianEmission.hpp. Passive implementation-independent publication API; no native factory construction. */
                action GetEmission {
                    doc /* Native std::shared_ptr<const GaussianEmissionFrame> GetEmission() const = 0. Declaration only; native Glue owns behavior. */
                    out item result : GaussianEmissionFrame;
                }
            }
            abstract part def DetectorGeometrySourceApi {
                doc /* Native glue::optics::api::DetectorGeometrySource; src/glue/optics/api/DetectorGeometry.hpp. Passive implementation-independent publication API; no native factory construction. */
                action GetDetectorGeometry {
                    doc /* Native std::shared_ptr<const DetectorGeometryFrame> GetDetectorGeometry() const = 0. Declaration only; native Glue owns behavior. */
                    out item result : DetectorGeometryFrame;
                }
            }
            item def GaussianEmissionFrame {
                doc /* Immutable native publication. Gaussian prescription lengths are meters, power is watts, phase radians; emissionPort is the existing world-to-body spatial state. */
                attribute physicalIdentity : String;
                attribute coherenceIdentity : String;
                attribute generation : Integer;
                attribute time_s : Real;
                item prescription : glueoptics::OpticsApi::ApiValue;
                item emissionPort : glueoptics::OpticsApi::ApiValue;
            }
            item def DetectorGeometryFrame {
                doc /* Immutable native publication. Physical columns/rows, pitchX_m/pitchY_m, activeCenter_m and sensorPort share one geometry owner; electronics do not belong here. */
                attribute physicalIdentity : String;
                attribute geometryRevision : String;
                attribute pixelCalibrationIdentity : String;
                attribute generation : Integer;
                attribute columns : Integer;
                attribute rows : Integer;
                attribute pitchX_m : Real;
                attribute pitchY_m : Real;
                attribute activeCenter_m : Real[2] ordered;
                item sensorPort : glueoptics::OpticsApi::ApiValue;
            }
            package motion {
                abstract part def ActuatorApi {
                    doc /* Native glue::optics::api::motion::Actuator; src/glue/optics/api/motion/Actuator.hpp. Scalar actuator interface with separate command, realized, and measured states. Raw API; no native factory instance is created. */
                    action SetCommand { doc /* Native signature: void SetCommand( double command ). Declaration only. */ }
                    action GetCommand { doc /* Native signature: double GetCommand(). Declaration only. */ }
                    action GetRealized { doc /* Native signature: double GetRealized(). Declaration only. */ }
                    action GetMeasured { doc /* Native signature: double GetMeasured(). Declaration only. */ }
                }
                abstract part def AngularActuatorApi :> glueoptics::glue_optics::api::motion::AngularPositionerApi {
                    doc /* Native glue::optics::api::motion::AngularActuator; src/glue/optics/api/motion/AngularActuator.hpp. Commandable two-axis mechanism with distinct realized and measured angles. Raw API; no native factory instance is created. */
                    action SetAngularCommand_deg { doc /* Native signature: void SetAngularCommand_deg( const Vector2d& angles_deg ). Declaration only. */ }
                    action GetAngularCommand_deg { doc /* Native signature: Vector2d GetAngularCommand_deg(). Declaration only. */ }
                    action GetMeasuredAngles_deg { doc /* Native signature: Vector2d GetMeasuredAngles_deg(). Declaration only. */ }
                }
                abstract part def AngularPositionerApi {
                    doc /* Native glue::optics::api::motion::AngularPositioner; src/glue/optics/api/motion/AngularPositioner.hpp. Query-only contract for a two-axis angular mechanism. Raw API; no native factory instance is created. */
                    action GetAngularPositionState { doc /* Native signature: AngularPositionState GetAngularPositionState(). Declaration only. */ }
                }
            }
            package control {
                abstract part def ScalarSignalApi {
                    doc /* Native glue::optics::api::control::ScalarSignal; src/glue/optics/api/control/ScalarSignal.hpp. Read-only interface to a scalar command or telemetry value. Raw API; no native factory instance is created. */
                    action GetValue { doc /* Native signature: double GetValue(). Declaration only. */ }
                }
            }
        }
        package objects {
            private import glueoptics::glue_optics::api::*;
            part def ActuatorController :> GlueCore::OrderObject {
                doc /* Native glue::optics::objects::ActuatorController; src/glue/optics/objects/ActuatorController.hpp. Transfers a scalar command signal to an interchangeable actuator. */
                ref part actuator : glueoptics::glue_optics::api::motion::ActuatorApi[1];
                ref part command : glueoptics::glue_optics::api::control::ScalarSignalApi[1];
                action GetAppliedCommand { doc /* Native signature: double GetAppliedCommand(). Declaration only. */ }
            }
            part def AngularActuatorController :> GlueCore::OrderObject {
                doc /* Native glue::optics::objects::AngularActuatorController; src/glue/optics/objects/AngularActuatorController.hpp. Transfers two scalar signals, in mechanical degrees, to a coupled angular actuator. */
                ref part actuator : glueoptics::glue_optics::api::motion::AngularActuatorApi[1];
                ref part firstCommand : glueoptics::glue_optics::api::control::ScalarSignalApi[1];
                ref part secondCommand : glueoptics::glue_optics::api::control::ScalarSignalApi[1];
                action GetAppliedCommand_deg { doc /* Native signature: const Vector2d& GetAppliedCommand_deg(). Declaration only. */ }
            }
            part def IntegralController :> GlueCore::OrderObject, glueoptics::glue_optics::api::control::ScalarSignalApi {
                doc /* Native glue::optics::objects::IntegralController; src/glue/optics/objects/IntegralController.hpp. Integrates a scalar error signal into a bounded scalar command. */
                attribute integralGain : Real[0..1] {
                    doc /* Native input integralGain; Command change per error unit per second. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute initialOutput : Real[0..1] {
                    doc /* Native input initialOutput; Controller command at initialization. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute limitsEnabled : Boolean[0..1] {
                    doc /* Native input limitsEnabled; Clamp the controller command to the configured output range. (Optional); native type bool; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute minimumOutput : Real[0..1] {
                    doc /* Native input minimumOutput; Inclusive lower controller command when limits are enabled. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute maximumOutput : Real[0..1] {
                    doc /* Native input maximumOutput; Inclusive upper controller command when limits are enabled. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part errorSignal : glueoptics::glue_optics::api::control::ScalarSignalApi[1];
                action SetIntegralGain { doc /* Native signature: void SetIntegralGain( double integralGain ). Declaration only. */ }
                action SetInitialOutput { doc /* Native signature: void SetInitialOutput( double initialOutput ). Declaration only. */ }
                action SetOutputLimits { doc /* Native signature: void SetOutputLimits( double minimumOutput, double maximumOutput ). Declaration only. */ }
                action ClearOutputLimits { doc /* Native signature: void ClearOutputLimits(). Declaration only. */ }
                action GetError { doc /* Native signature: double GetError(). Declaration only. */ }
                action IsSaturated { doc /* Native signature: bool IsSaturated(). Declaration only. */ }
            }
            part def LinearCombinationSignal :> GlueCore::OrderObject, glueoptics::glue_optics::api::control::ScalarSignalApi {
                doc /* Native glue::optics::objects::LinearCombinationSignal; src/glue/optics/objects/LinearCombinationSignal.hpp. Forms a weighted sum of scalar signals for control allocation and sensor fusion. */
                attribute coefficients : Real[0..*] ordered {
                    doc /* Native input coefficients; Ordered coefficients applied to the referenced scalar signals.; native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute offset : Real[0..1] {
                    doc /* Native input offset; Constant added to the weighted sum. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part signals : glueoptics::glue_optics::api::control::ScalarSignalApi[1..*] ordered;
                action SetCoefficients { doc /* Native signature: void SetCoefficients( const std::vector<double>& coefficients ). Declaration only. */ }
                action SetOffset { doc /* Native signature: void SetOffset( double offset ). Declaration only. */ }
            }
            part def MotionModeAllocator :> GlueCore::OrderObject {
                doc /* Native glue::optics::objects::MotionModeAllocator; src/glue/optics/objects/MotionModeAllocator.hpp. Maps logical motion-mode coordinates to interchangeable scalar actuators. */
                attribute modeCoordinates : Real[0..*] ordered {
                    doc /* Native input modeCoordinates; Logical motion-mode coordinates supplied to the allocation matrix.; native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute commandOffsets : Real[0..*] ordered {
                    doc /* Native input commandOffsets; Physical actuator commands corresponding to zero logical coordinates.; native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute allocationMatrix : Real[0..*] ordered {
                    doc /* Native input allocationMatrix; Row-major actuator-by-mode matrix that maps logical coordinates to actuator commands.; native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part actuators : glueoptics::glue_optics::api::motion::ActuatorApi[1..*] ordered;
                action SetModeCoordinates { doc /* Native signature: void SetModeCoordinates( const std::vector<double>& modeCoordinates ). Declaration only. */ }
                action SetCommandOffsets { doc /* Native signature: void SetCommandOffsets( const std::vector<double>& commandOffsets ). Declaration only. */ }
                action SetAllocationMatrix { doc /* Native signature: void SetAllocationMatrix( const std::vector<double>& allocationMatrix ). Declaration only. */ }
                action GetActuatorCommands { doc /* Native signature: const std::vector<double>& GetActuatorCommands(). Declaration only. */ }
            }
            part def PlacedElementBase :> GlueCore::Object {
                doc /* Native glue::optics::objects::PlacedElementBase; src/glue/optics/objects/PlacedElementBase.hpp. Shared Glue inputs for a placed native optic element. */
                attribute center : Real[0..*] ordered {
                    doc /* Native input center; Optic placement center in millimeters. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute rotation : Real[0..*] ordered {
                    doc /* Native input rotation; Optic Euler rotation in degrees. (Optional); native type LinAlg::Vector<double, 3ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute alignmentOffset : Real[0..*] ordered {
                    doc /* Native input alignmentOffset; Optional optic-local alignment translation delta in millimeters. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute alignmentRotation : Real[0..*] ordered {
                    doc /* Native input alignmentRotation; Optional alignment Euler rotation delta in degrees. (Optional); native type LinAlg::Vector<double, 3ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute visualizationRole : String[0..1] {
                    doc /* Native input visualizationRole; Viewer role: physical or measurement-plane. (Optional); native type glue::optics::system::VisualizationRole; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute responseFaceIndices : Integer[0..*] ordered {
                    doc /* Native input responseFaceIndices; Native face index corresponding to each response reference. (Optional); native type std::vector<int, std::allocator<int> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part responses : glueoptics::glue_optics::api::OpticalResponseProviderApi[0..*] ordered;
                action SetFaceResponses { doc /* Native signature: void SetFaceResponses( std::vector<int> faceIndices , std::vector<glue::optics::api::OpticalResponseProviderPtr> responses ). Declaration only. */ }
                action SetVisualizationRole { doc /* Native signature: void SetVisualizationRole( glue::optics::system::VisualizationRole role ). Declaration only. */ }
            }
            part def AttachedFrame :> GlueCore::Object, glueoptics::glue_optics::api::SpatialStateProviderApi {
                doc /* Native glue::optics::objects::AttachedFrame; src/glue/optics/objects/AttachedFrame.hpp. Reference frame attached at a fixed pose under a parent spatial state. */
                attribute position : Real[0..*] ordered {
                    doc /* Native input position; Attached-frame origin expressed in the parent frame. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute rotation : Real[0..*] ordered {
                    doc /* Native input rotation; Attached-frame xyz Euler orientation relative to the parent frame. (Optional); native type LinAlg::Vector<double, 3ul>; IO units rad. Native collection parser remains authoritative. */
                }
                ref part parentState : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                action SetPoseInParent { doc /* Native signature: void SetPoseInParent( const glue::optics::Vector3d& position_m , const glue::optics::Vector3d& rotation_deg ). Declaration only. */ }
            }
            part def FirstOrderActuator :> GlueCore::OrderObject, glueoptics::glue_optics::api::motion::ActuatorApi {
                doc /* Native glue::optics::objects::FirstOrderActuator; src/glue/optics/objects/FirstOrderActuator.hpp. Glue-facing scalar actuator response with distinct command, realized, and measured states. */
                attribute command : Real[0..1] {
                    doc /* Native input command; Requested actuator coordinate in caller-defined units. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute initialRealized : Real[0..1] {
                    doc /* Native input initialRealized; Initial physical actuator coordinate in caller-defined units. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute timeConstant : Real[0..1] {
                    doc /* Native input timeConstant; First-order actuator response time constant; zero is ideal. (Optional); native type double; IO units s. Native collection parser remains authoritative. */
                }
                attribute measurementBias : Real[0..1] {
                    doc /* Native input measurementBias; Constant offset added only to the measured output. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute limitsEnabled : Boolean[0..1] {
                    doc /* Native input limitsEnabled; Enforce the configured actuator coordinate range. (Optional); native type bool; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute minimum : Real[0..1] {
                    doc /* Native input minimum; Inclusive lower actuator coordinate. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute maximum : Real[0..1] {
                    doc /* Native input maximum; Inclusive upper actuator coordinate. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute limitPolicy : String[0..1] {
                    doc /* Native input limitPolicy; Out-of-range behavior: Reject or Clamp. (Optional); native type glue::optics::system::MotionLimitPolicy; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                action SetInitialRealized { doc /* Native signature: void SetInitialRealized( double realized ). Declaration only. */ }
                action SetTimeConstant_s { doc /* Native signature: void SetTimeConstant_s( double timeConstant_s ). Declaration only. */ }
                action SetMeasurementBias { doc /* Native signature: void SetMeasurementBias( double measurementBias ). Declaration only. */ }
                action SetMotionLimits { doc /* Native signature: void SetMotionLimits( double minimum, double maximum , glue::optics::system::MotionLimitPolicy policy = glue::optics::system::MotionLimitPolicy::REJECT ). Declaration only. */ }
                action ClearMotionLimits { doc /* Native signature: void ClearMotionLimits(). Declaration only. */ }
            }
            part def FsmModel :> GlueCore::OrderObject, glueoptics::glue_optics::api::motion::AngularActuatorApi {
                doc /* Native glue::optics::objects::FsmModel; src/glue/optics/objects/FsmModel.hpp. Glue-facing coupled FSM model with a configurable internal sample clock. */
                attribute samplePeriod : Real[0..1] {
                    doc /* Native input samplePeriod; Internal plant/controller sample period; discrete matrices must match this period. Defaults to 50 microseconds. (Optional); native type double; IO units s. Native collection parser remains authoritative. */
                }
                attribute derivativeFilterCutoff : Real[0..1] {
                    doc /* Native input derivativeFilterCutoff; Positive derivative filter cutoff; defaults to 5 kHz. (Optional); native type double; IO units Hz. Native collection parser remains authoritative. */
                }
                attribute dacNumBits : Integer[0..1] {
                    doc /* Native input dacNumBits; DAC and command quantization bits, from 2 through 24; defaults to 16. (Optional); native type unsigned int; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute adcNumBits : Integer[0..1] {
                    doc /* Native input adcNumBits; Frequency-response injection ADC bits, from 2 through 24; defaults to 12. (Optional); native type unsigned int; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute stateCount : Integer[1] {
                    doc /* Native input stateCount; Number of states in the coupled two-axis plant.; native type unsigned long; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute A : Real[0..*] ordered {
                    doc /* Native input A; Row-major stateCount by stateCount discrete state transition matrix.; native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute B : Real[0..*] ordered {
                    doc /* Native input B; Row-major stateCount by 2 drive input matrix.; native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute C : Real[0..*] ordered {
                    doc /* Native input C; Row-major 2 by stateCount measured position matrix.; native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute D : Real[0..*] ordered {
                    doc /* Native input D; Row-major 2 by 2 matrix; this controller requires zero direct feedthrough.; native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute initialState : Real[0..*] ordered {
                    doc /* Native input initialState; Initial state vector with stateCount entries.; native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute command : Real[0..*] ordered {
                    doc /* Native input command; Requested cardinal X/Y position in the digital twin's measurement coordinates. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute disturbance : Real[0..*] ordered {
                    doc /* Native input disturbance; X/Y disturbance added to plant position and visible in feedback. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute sensorNoise : Real[0..*] ordered {
                    doc /* Native input sensorNoise; X/Y noise added only to the feedback measurement. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute mode : Real[0..*] ordered {
                    doc /* Native input mode; Ten MCU mode values; empty selects enabled closed-loop operation. See tools/fsm/README.md. (Optional); native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute gains : Real[0..*] ordered {
                    doc /* Native input gains; Initial X P/I/D then Y P/I/D gains.; native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute positionToAngle : Real[0..*] ordered {
                    doc /* Native input positionToAngle; Optional row-major 2 by 2 displacement-to-mechanical-tip/tilt matrix, in deg/mm. Required for the angular API. (Optional); native type std::vector<double, std::allocator<double> >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute angleOffset : Real[0..*] ordered {
                    doc /* Native input angleOffset; Mechanical X tip / Y tilt at zero native displacement. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                action GetSample { doc /* Native signature: const system::FsmSample& GetSample(). Declaration only. */ }
                action HasAngularCalibration { doc /* Native signature: bool HasAngularCalibration(). Declaration only. */ }
            }
            part def GimbalFrame :> glueoptics::glue_optics::objects::AttachedFrame, glueoptics::glue_optics::api::motion::AngularPositionerApi {
                doc /* Native glue::optics::objects::GimbalFrame; src/glue/optics/objects/GimbalFrame.hpp. Attached frame rotated by azimuth and elevation actuators. */
                attribute angles : Real[0..*] ordered {
                    doc /* Native input angles; Static azimuth and elevation used when actuators are absent. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute minimumAngles : Real[0..*] ordered {
                    doc /* Native input minimumAngles; Inclusive lower azimuth and elevation limits. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute maximumAngles : Real[0..*] ordered {
                    doc /* Native input maximumAngles; Inclusive upper azimuth and elevation limits. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute limitsEnabled : Boolean[0..1] {
                    doc /* Native input limitsEnabled; Enforce the configured physical azimuth and elevation limits. (Optional); native type bool; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute limitPolicy : String[0..1] {
                    doc /* Native input limitPolicy; Out-of-range behavior: Reject or Clamp. (Optional); native type glue::optics::system::MotionLimitPolicy; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part azimuthActuator : glueoptics::glue_optics::api::motion::ActuatorApi[0..1];
                ref part elevationActuator : glueoptics::glue_optics::api::motion::ActuatorApi[0..1];
                action SetAngles_deg { doc /* Native signature: void SetAngles_deg( const glue::optics::Vector2d& angles_deg ). Declaration only. */ }
                action SetActuators { doc /* Native signature: void SetActuators( const glue::optics::api::motion::ActuatorPtr& azimuthActuator , const glue::optics::api::motion::ActuatorPtr& elevationActuator ). Declaration only. */ }
                action GetAngles_deg { doc /* Native signature: glue::optics::Vector2d GetAngles_deg(). Declaration only. */ }
                action SetAngularLimits_deg { doc /* Native signature: void SetAngularLimits_deg( const glue::optics::Vector2d& minimum_deg , const glue::optics::Vector2d& maximum_deg , glue::optics::system::MotionLimitPolicy policy = glue::optics::system::MotionLimitPolicy::REJECT ). Declaration only. */ }
                action ClearAngularLimits { doc /* Native signature: void ClearAngularLimits(). Declaration only. */ }
            }
            part def LinearStage :> glueoptics::glue_optics::objects::StageBase {
                doc /* Native glue::optics::objects::LinearStage; src/glue/optics/objects/LinearStage.hpp. Glue bench component that translates its children along one local axis. */
                attribute axis : Real[0..*] ordered {
                    doc /* Native input axis; Stage-local translation axis; normalized internally. (Optional); native type LinAlg::Vector<double, 3ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute position : Real[0..1] {
                    doc /* Native input position; Actual stage translation along its local axis. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute minimumPosition : Real[0..1] {
                    doc /* Native input minimumPosition; Inclusive lower travel limit. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute maximumPosition : Real[0..1] {
                    doc /* Native input maximumPosition; Inclusive upper travel limit. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                ref part actuator : glueoptics::glue_optics::api::motion::ActuatorApi[0..1];
                action SetAxis { doc /* Native signature: void SetAxis( const Vector3d& axis ). Declaration only. */ }
                action SetPosition_mm { doc /* Native signature: void SetPosition_mm( double position_mm ). Declaration only. */ }
                action SetTravelLimits_mm { doc /* Native signature: void SetTravelLimits_mm( double minimum_mm, double maximum_mm , glue::optics::system::MotionLimitPolicy policy = glue::optics::system::MotionLimitPolicy::REJECT ). Declaration only. */ }
                action ClearTravelLimits { doc /* Native signature: void ClearTravelLimits(). Declaration only. */ }
                action SetActuator { doc /* Native signature: void SetActuator( glue::optics::api::motion::ActuatorPtr actuator ). Declaration only. */ }
            }
            part def Mount :> GlueCore::Object, glueoptics::glue_optics::api::BenchComponentApi {
                doc /* Native glue::optics::objects::Mount; src/glue/optics/objects/Mount.hpp. Glue aggregate that applies one shared mount pose to a referenced list of child bench components. */
                attribute center : Real[0..*] ordered {
                    doc /* Native input center; Mount placement center in millimeters. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute rotation : Real[0..*] ordered {
                    doc /* Native input rotation; Mount Euler rotation in degrees. (Optional); native type LinAlg::Vector<double, 3ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute alignmentOffset : Real[0..*] ordered {
                    doc /* Native input alignmentOffset; Optional mount-local alignment translation delta in millimeters. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute alignmentRotation : Real[0..*] ordered {
                    doc /* Native input alignmentRotation; Optional mount additive xyz Euler rotation delta in degrees. (Optional); native type LinAlg::Vector<double, 3ul>; IO units rad. Native collection parser remains authoritative. */
                }
                ref part componentFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[0..1];
                ref part rootFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[0..1];
                ref part components : glueoptics::glue_optics::api::BenchComponentApi[1..*] ordered;
                action SetFrames { doc /* Native signature: void SetFrames( const glue::optics::api::SpatialStateProviderPtr& rootFrame , const glue::optics::api::SpatialStateProviderPtr& componentFrame ). Declaration only. */ }
            }
            part def StageBase :> GlueCore::Object, glueoptics::glue_optics::api::BenchComponentApi {
                doc /* Native glue::optics::objects::StageBase; src/glue/optics/objects/StageBase.hpp. Shared Glue composition behavior for mechanical stages. */
                attribute center : Real[0..*] ordered {
                    doc /* Native input center; Stage pivot or base origin in the parent frame. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute rotation : Real[0..*] ordered {
                    doc /* Native input rotation; Stage-frame Euler rotation in the parent frame. (Optional); native type LinAlg::Vector<double, 3ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute limitsEnabled : Boolean[0..1] {
                    doc /* Native input limitsEnabled; Enforce the configured physical motion limits. (Optional); native type bool; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute limitPolicy : String[0..1] {
                    doc /* Native input limitPolicy; Out-of-range behavior: Reject or Clamp. (Optional); native type glue::optics::system::MotionLimitPolicy; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part components : glueoptics::glue_optics::api::BenchComponentApi[1..*] ordered;
                action SetBasePose { doc /* Native signature: void SetBasePose( const Vector3d& center_mm , const Vector3d& rotation_deg ). Declaration only. */ }
                action SetLimitsEnabled { doc /* Native signature: void SetLimitsEnabled( bool enabled ). Declaration only. */ }
                action SetLimitPolicy { doc /* Native signature: void SetLimitPolicy( glue::optics::system::MotionLimitPolicy policy ). Declaration only. */ }
            }
            part def TipTiltStage :> glueoptics::glue_optics::objects::StageBase, glueoptics::glue_optics::api::motion::AngularPositionerApi {
                doc /* Native glue::optics::objects::TipTiltStage; src/glue/optics/objects/TipTiltStage.hpp. Glue bench component that rotates its children about a local X/Y pivot. */
                attribute angles : Real[0..*] ordered {
                    doc /* Native input angles; Actual rotations about the stage-local X and Y axes. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute minimumAngles : Real[0..*] ordered {
                    doc /* Native input minimumAngles; Inclusive lower angular limits for local X and Y. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute maximumAngles : Real[0..*] ordered {
                    doc /* Native input maximumAngles; Inclusive upper angular limits for local X and Y. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                ref part positioner : glueoptics::glue_optics::api::motion::AngularPositionerApi[0..1];
                ref part xActuator : glueoptics::glue_optics::api::motion::ActuatorApi[0..1];
                ref part yActuator : glueoptics::glue_optics::api::motion::ActuatorApi[0..1];
                action SetAngles_deg { doc /* Native signature: void SetAngles_deg( const Vector2d& angles_deg ). Declaration only. */ }
                action SetAngularLimits_deg { doc /* Native signature: void SetAngularLimits_deg( const Vector2d& minimum_deg, const Vector2d& maximum_deg , glue::optics::system::MotionLimitPolicy policy = glue::optics::system::MotionLimitPolicy::REJECT ). Declaration only. */ }
                action ClearAngularLimits { doc /* Native signature: void ClearAngularLimits(). Declaration only. */ }
                action SetAngularPositioner { doc /* Native signature: void SetAngularPositioner( glue::optics::api::motion::AngularPositionerPtr positioner ). Declaration only. */ }
                action SetActuators { doc /* Native signature: void SetActuators( glue::optics::api::motion::ActuatorPtr xActuator , glue::optics::api::motion::ActuatorPtr yActuator ). Declaration only. */ }
            }
            part def AnnularVolumeElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::AnnularVolumeElement; src/glue/optics/objects/AnnularVolumeElement.hpp. Glue wrapper for a closed elliptical annular volume. */
                attribute frontInnerRadius : Real[0..*] ordered {
                    doc /* Native input frontInnerRadius; Front reference-plane inner ellipse semiaxes. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute rearInnerRadius : Real[0..*] ordered {
                    doc /* Native input rearInnerRadius; Rear reference-plane inner ellipse semiaxes. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute frontOuterRadius : Real[0..*] ordered {
                    doc /* Native input frontOuterRadius; Front reference-plane outer ellipse semiaxes. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute rearOuterRadius : Real[0..*] ordered {
                    doc /* Native input rearOuterRadius; Rear reference-plane outer ellipse semiaxes. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute length : Real[0..1] {
                    doc /* Native input length; Distance between end-face reference planes along local Z. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute frontRotation : Real[0..*] ordered {
                    doc /* Native input frontRotation; Front end-face rotations about local X and Y. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute rearRotation : Real[0..*] ordered {
                    doc /* Native input rearRotation; Rear end-face rotations about local X and Y. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute material : String[0..1] {
                    doc /* Native input material; Catalog medium inside the annular wall. (Optional); native type glue::optics::media::MaterialId; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute tr : Real[0..*] ordered {
                    doc /* Native input tr; Per-face transmission/reflection/absorption/isolation tuple. (Optional); native type std::array<double, 4ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def ApertureStopElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::ApertureStopElement; src/glue/optics/objects/ApertureStopElement.hpp. Glue wrapper for a circular native aperture stop. */
                attribute radius : Real[0..1] {
                    doc /* Native input radius; Circular pass-through radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
            }
            part def Bench :> GlueCore::Object, glueoptics::glue_optics::api::BenchApi {
                doc /* Native glue::optics::objects::Bench; src/glue/optics/objects/Bench.hpp. Glue aggregate that composes a native bench from referenced bench components. */
                attribute ambientMaterial : String[0..1] {
                    doc /* Native input ambientMaterial; Native optical medium surrounding all top-level solids. (Optional); native type glue::optics::media::MaterialId; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part containedElements : glueoptics::glue_optics::api::OpticElementApi[0..*] ordered;
                ref part containingElements : glueoptics::glue_optics::api::OpticElementApi[0..*] ordered;
                ref part elements : glueoptics::glue_optics::api::BenchComponentApi[1..*] ordered;
                action GetElementCount { doc /* Native signature: std::size_t GetElementCount(). Declaration only. */ }
                action GetMesh { doc /* Native signature: const glue::optics::Mesh& GetMesh(). Declaration only. */ }
                action GetMeshPointCount { doc /* Native signature: std::size_t GetMeshPointCount(). Declaration only. */ }
                action SetContainment { doc /* Native signature: void SetContainment( std::vector<glue::optics::api::OpticElementPtr> containedElements , std::vector<glue::optics::api::OpticElementPtr> containingElements ). Declaration only. */ }
            }
            part def CadElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::CadElement; src/glue/optics/objects/CadElement.hpp. Placed STEP assembly with one uniform material and optical response. */
                attribute file : String[1] {
                    doc /* Native input file; Path to the original STEP assembly or solid.; native type path; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute scale : Real[0..1] {
                    doc /* Native input scale; Dimensionless scale applied after converting STEP units to millimeters. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute material : String[0..1] {
                    doc /* Native input material; Uniform catalog medium inside every imported solid. (Optional); native type glue::optics::media::MaterialId; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute tr : Real[0..*] ordered {
                    doc /* Native input tr; Uniform transmission/reflection/absorption/isolation tuple. (Optional); native type std::array<double, 4ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def CircularFrustumElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::CircularFrustumElement; src/glue/optics/objects/CircularFrustumElement.hpp. Glue wrapper for a native circular frustum. */
                attribute frontRadius : Real[0..1] {
                    doc /* Native input frontRadius; Front-face radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute rearRadius : Real[0..1] {
                    doc /* Native input rearRadius; Rear-face radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute length : Real[0..1] {
                    doc /* Native input length; Frustum length along local Z in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute material : String[0..1] {
                    doc /* Native input material; Native medium inside the circular frustum. (Optional); native type glue::optics::media::MaterialId; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute tr : Real[0..*] ordered {
                    doc /* Native input tr; Per-face transmission/reflection/absorption/isolation tuple. (Optional); native type std::array<double, 4ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def DetectorElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::DetectorElement; src/glue/optics/objects/DetectorElement.hpp. Glue wrapper for a native detector surface optic. */
                attribute radius : Real[0..1] {
                    doc /* Native input radius; Detector clear radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute axisX : Real[0..*] ordered {
                    doc /* Native input axisX; Detector local x readout axis. (Optional); native type LinAlg::Vector<double, 3ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute axisY : Real[0..*] ordered {
                    doc /* Native input axisY; Detector local y readout axis. (Optional); native type LinAlg::Vector<double, 3ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute axisFrame : String[0..1] {
                    doc /* Native input axisFrame; Coordinate frame for the detector readout axes: Local or Bench. (Optional); native type glue::optics::surface_optics::DetectorAxisFrame; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute pixelCount : Integer[0..*] ordered {
                    doc /* Native input pixelCount; Logical detector pixel count along the local x and y axes. (Optional); native type std::array<int, 2ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute tr : Real[0..*] ordered {
                    doc /* Native input tr; Detector transmission/reflection/absorption/isolation tuple. (Optional); native type std::array<double, 4ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute 'rectangularAperture.center' : Real[0..*] ordered {
                    doc /* Native input rectangularAperture.center; Optional rectangular detector aperture center in readout coordinates. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute 'rectangularAperture.halfWidth' : Real[0..*] ordered {
                    doc /* Native input rectangularAperture.halfWidth; Optional detector aperture half widths along local X and Y. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute 'rectangularAperture.angle' : Real[0..1] {
                    doc /* Native input rectangularAperture.angle; Optional rectangular aperture angle in readout coordinates. (Optional); native type double; IO units rad. Native collection parser remains authoritative. */
                }
                attribute 'activeArea.center_mm' : Real[0..*] ordered {
                    doc /* Native input activeArea.center_mm; Optional active-area ellipse center in readout coordinates. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute 'activeArea.radii_mm' : Real[0..*] ordered {
                    doc /* Native input activeArea.radii_mm; Optional active-area ellipse semi-axis radii. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute 'activeArea.angle_deg' : Real[0..1] {
                    doc /* Native input activeArea.angle_deg; Optional active-area ellipse angle in readout coordinates. (Optional); native type double; IO units rad. Native collection parser remains authoritative. */
                }
            }
            part def DiodeElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::DiodeElement; src/glue/optics/objects/DiodeElement.hpp. Glue wrapper for a native diode sensor surface. */
                attribute radius : Real[0..1] {
                    doc /* Native input radius; Diode clear radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
            }
            part def DoubletElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::DoubletElement; src/glue/optics/objects/DoubletElement.hpp. Glue wrapper for a native doublet lens. */
                attribute radius : Real[0..1] {
                    doc /* Native input radius; Doublet clear radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute rc1 : Real[0..1] {
                    doc /* Native input rc1; Surface 1 radius of curvature in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute rc2 : Real[0..1] {
                    doc /* Native input rc2; Surface 2 radius of curvature in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute rc3 : Real[0..1] {
                    doc /* Native input rc3; Surface 3 radius of curvature in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute thickness : Real[0..*] ordered {
                    doc /* Native input thickness; Doublet element thicknesses in millimeters. (Optional); native type std::array<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute material1 : String[0..1] {
                    doc /* Native input material1; First doublet glass catalog name. (Optional); native type glue::optics::media::MaterialId; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute material2 : String[0..1] {
                    doc /* Native input material2; Second doublet glass catalog name. (Optional); native type glue::optics::media::MaterialId; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def LensElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::LensElement; src/glue/optics/objects/LensElement.hpp. Glue wrapper for a closed native singlet lens. */
                attribute frontCurvatureRadius : Real[0..1] {
                    doc /* Native input frontCurvatureRadius; Front-face radius of curvature; zero selects a plane. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute frontConicConstant : Real[0..1] {
                    doc /* Native input frontConicConstant; Front-face conic constant. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute frontClearRadius : Real[0..1] {
                    doc /* Native input frontClearRadius; Front-face clear optical radius. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute frontEdgeRadius : Real[0..1] {
                    doc /* Native input frontEdgeRadius; Physical radius at the front edge. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute centerThickness : Real[0..1] {
                    doc /* Native input centerThickness; Vertex-to-vertex thickness along local positive Z. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute rearCurvatureRadius : Real[0..1] {
                    doc /* Native input rearCurvatureRadius; Rear-face radius of curvature; zero selects a plane. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute rearConicConstant : Real[0..1] {
                    doc /* Native input rearConicConstant; Rear-face conic constant. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute rearClearRadius : Real[0..1] {
                    doc /* Native input rearClearRadius; Rear-face clear optical radius. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute rearEdgeRadius : Real[0..1] {
                    doc /* Native input rearEdgeRadius; Physical radius at the rear edge. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute material : String[0..1] {
                    doc /* Native input material; Native medium inside the lens. (Optional); native type glue::optics::media::MaterialId; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def MirrorElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::MirrorElement; src/glue/optics/objects/MirrorElement.hpp. Glue wrapper for a native mirror surface optic. */
                attribute radius : Real[0..1] {
                    doc /* Native input radius; Mirror clear radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
            }
            part def OapElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::OapElement; src/glue/optics/objects/OapElement.hpp. Glue wrapper for a native off-axis parabolic mirror. */
                attribute radius : Real[0..1] {
                    doc /* Native input radius; OAP clear radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute rc : Real[0..1] {
                    doc /* Native input rc; OAP parent radius of curvature in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute xc : Real[0..1] {
                    doc /* Native input xc; OAP off-axis decenter in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute yc : Real[0..1] {
                    doc /* Native input yc; OAP off-axis decenter in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
            }
            part def ParaxialLensElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::ParaxialLensElement; src/glue/optics/objects/ParaxialLensElement.hpp. Glue wrapper for an ideal zero-thickness paraxial lens. */
                attribute halfWidth : Real[0..*] ordered {
                    doc /* Native input halfWidth; Positive local X/Y aperture half widths. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute focalLength : Real[0..*] ordered {
                    doc /* Native input focalLength; Independent local X/Y focal lengths measured in air. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute apertureShape : String[0..1] {
                    doc /* Native input apertureShape; Elliptical or Rectangular aperture. (Optional); native type glue::optics::surface_optics::ApertureShape; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def PellicleElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::PellicleElement; src/glue/optics/objects/PellicleElement.hpp. Glue wrapper for a native pellicle optic. */
                attribute radius : Real[0..1] {
                    doc /* Native input radius; Pellicle clear radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute transmit : Real[0..1] {
                    doc /* Native input transmit; Pellicle transmission coefficient. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute reflect : Real[0..1] {
                    doc /* Native input reflect; Pellicle reflection coefficient. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute absorb : Real[0..1] {
                    doc /* Native input absorb; Pellicle absorption coefficient. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def RectangularVolumeElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::RectangularVolumeElement; src/glue/optics/objects/RectangularVolumeElement.hpp. Glue wrapper for a native rectangular solid. */
                attribute frontHalfWidth : Real[0..*] ordered {
                    doc /* Native input frontHalfWidth; Front X/Y half widths in millimeters. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute rearHalfWidth : Real[0..*] ordered {
                    doc /* Native input rearHalfWidth; Rear X/Y half widths in millimeters. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute length : Real[0..1] {
                    doc /* Native input length; Solid length along local Z in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute material : String[0..1] {
                    doc /* Native input material; Native medium inside the rectangular solid. (Optional); native type glue::optics::media::MaterialId; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute tr : Real[0..*] ordered {
                    doc /* Native input tr; Per-face transmission/reflection/absorption/isolation tuple. (Optional); native type std::array<double, 4ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def SurfaceOpticElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::SurfaceOpticElement; src/glue/optics/objects/SurfaceOpticElement.hpp. Glue wrapper for a generic native one-surface optic. */
                attribute surfaceType : String[0..1] {
                    doc /* Native input surfaceType; Surface type: Flat, Conic, or Cone. (Optional); native type glue::optics::objects::SurfaceType; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute apertureShape : String[0..1] {
                    doc /* Native input apertureShape; Surface aperture shape: Circular or Rectangular. (Optional); native type glue::optics::objects::SurfaceApertureShape; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute radius : Real[0..1] {
                    doc /* Native input radius; Surface optic clear radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute halfWidth : Real[0..*] ordered {
                    doc /* Native input halfWidth; Rectangular aperture X/Y half widths in millimeters. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute rc : Real[0..1] {
                    doc /* Native input rc; Surface radius of curvature in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute k : Real[0..1] {
                    doc /* Native input k; Conic constant for Conic surfaces. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute xc : Real[0..1] {
                    doc /* Native input xc; Surface x decenter in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute yc : Real[0..1] {
                    doc /* Native input yc; Surface y decenter in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute height : Real[0..1] {
                    doc /* Native input height; Cone height in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute coneStart : Real[0..*] ordered {
                    doc /* Native input coneStart; Cone start as axial position and radius in millimeters. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute coneEnd : Real[0..*] ordered {
                    doc /* Native input coneEnd; Cone end as axial position and radius in millimeters. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute tr : Real[0..*] ordered {
                    doc /* Native input tr; Transmission/reflection/absorption/isolation tuple. (Optional); native type std::array<double, 4ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def VolumeSingleElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::VolumeSingleElement; src/glue/optics/objects/VolumeSingleElement.hpp. Glue wrapper for a generic native two-surface transmissive optic. */
                attribute surface1Type : String[0..1] {
                    doc /* Native input surface1Type; Surface 1 type: Flat, Conic, or Cone. (Optional); native type glue::optics::objects::SurfaceType; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute surface2Type : String[0..1] {
                    doc /* Native input surface2Type; Surface 2 type: Flat, Conic, or Cone. (Optional); native type glue::optics::objects::SurfaceType; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute radius1 : Real[0..1] {
                    doc /* Native input radius1; Surface 1 clear radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute radius2 : Real[0..1] {
                    doc /* Native input radius2; Surface 2 clear radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute rc1 : Real[0..1] {
                    doc /* Native input rc1; Surface 1 radius of curvature in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute rc2 : Real[0..1] {
                    doc /* Native input rc2; Surface 2 radius of curvature in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute k1 : Real[0..1] {
                    doc /* Native input k1; Surface 1 conic constant. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute k2 : Real[0..1] {
                    doc /* Native input k2; Surface 2 conic constant. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute xc1 : Real[0..1] {
                    doc /* Native input xc1; Surface 1 x decenter in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute yc1 : Real[0..1] {
                    doc /* Native input yc1; Surface 1 y decenter in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute xc2 : Real[0..1] {
                    doc /* Native input xc2; Surface 2 x decenter in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute yc2 : Real[0..1] {
                    doc /* Native input yc2; Surface 2 y decenter in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute height1 : Real[0..1] {
                    doc /* Native input height1; Surface 1 cone height in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute height2 : Real[0..1] {
                    doc /* Native input height2; Surface 2 cone height in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute thickness : Real[0..1] {
                    doc /* Native input thickness; Element center thickness in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute angle : Real[0..1] {
                    doc /* Native input angle; Surface 2 wedge angle in degrees. (Optional); native type double; IO units rad. Native collection parser remains authoritative. */
                }
                attribute material : String[0..1] {
                    doc /* Native input material; Volume glass catalog name. (Optional); native type glue::optics::media::MaterialId; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def WedgeElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::WedgeElement; src/glue/optics/objects/WedgeElement.hpp. Glue wrapper for a closed native circular wedge. */
                attribute radius : Real[0..1] {
                    doc /* Native input radius; Wedge physical radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute centerThickness : Real[0..1] {
                    doc /* Native input centerThickness; Vertex separation along local Z in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute frontRotation : Real[0..*] ordered {
                    doc /* Native input frontRotation; Front-face Euler X/Y rotation in degrees. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute rearRotation : Real[0..*] ordered {
                    doc /* Native input rearRotation; Rear-face Euler X/Y rotation in degrees. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute material : String[0..1] {
                    doc /* Native input material; Wedge glass catalog name. (Optional); native type glue::optics::media::MaterialId; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute tr : Real[0..*] ordered {
                    doc /* Native input tr; Per-face transmission/reflection/absorption/isolation tuple. (Optional); native type std::array<double, 4ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def TabulatedOpticalResponse :> GlueCore::Object, glueoptics::glue_optics::api::OpticalResponseProviderApi {
                doc /* Native glue::optics::objects::TabulatedOpticalResponse; src/glue/optics/objects/TabulatedOpticalResponse.hpp. Glue object that builds a native tabulated optical response. */
                attribute wavelengths : Real[0..*] ordered {
                    doc /* Native input wavelengths; Sample wavelengths in nanometers.; native type std::vector<double, std::allocator<double> >; IO units m. Native collection parser remains authoritative. */
                }
                attribute incidenceAngles : Real[0..*] ordered {
                    doc /* Native input incidenceAngles; Sample incidence angles in degrees.; native type std::vector<double, std::allocator<double> >; IO units rad. Native collection parser remains authoritative. */
                }
                attribute responseValues : Real[0..*] ordered {
                    doc /* Native input responseValues; First-side TRAI tuple for each wavelength-and-angle sample.; native type std::vector<std::array<double, 4ul>, std::allocator<std::array<double, 4ul> > >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute secondSideWavelengths : Real[0..*] ordered {
                    doc /* Native input secondSideWavelengths; Optional second-side sample wavelengths in nanometers. (Optional); native type std::vector<double, std::allocator<double> >; IO units m. Native collection parser remains authoritative. */
                }
                attribute secondSideIncidenceAngles : Real[0..*] ordered {
                    doc /* Native input secondSideIncidenceAngles; Optional second-side incidence angles in degrees. (Optional); native type std::vector<double, std::allocator<double> >; IO units rad. Native collection parser remains authoritative. */
                }
                attribute secondSideResponseValues : Real[0..*] ordered {
                    doc /* Native input secondSideResponseValues; Optional second-side TRAI tuple for each sample. (Optional); native type std::vector<std::array<double, 4ul>, std::allocator<std::array<double, 4ul> > >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute cosineAngleInterpolation : Boolean[0..1] {
                    doc /* Native input cosineAngleInterpolation; Interpolate between the cosines of tabulated incidence angles. (Optional); native type bool; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute identity : String[0..1] {
                    doc /* Native input identity; Optional source coating or response identity recorded in trace diagnostics. (Optional); native type string; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute lowerIndexAngleConvention : Boolean[0..1] {
                    doc /* Native input lowerIndexAngleConvention; Evaluate incidence angle in the lower-index interface medium. (Optional); native type bool; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                action SetSamples { doc /* Native signature: void SetSamples( const std::vector<responses::OpticalResponseSample>& samples , bool cosineAngleInterpolation = false ). Declaration only. */ }
                action SetMetadata { doc /* Native signature: void SetMetadata( std::string identity, bool lowerIndexAngleConvention = false ). Declaration only. */ }
            }
            part def DetectorErrorSignal :> GlueCore::OrderObject, glueoptics::glue_optics::api::control::ScalarSignalApi {
                doc /* Native glue::optics::objects::DetectorErrorSignal; src/glue/optics/objects/DetectorErrorSignal.hpp. Scalar control signal selecting one axis of a calibrated detector error. */
                attribute axis : String[0..1] {
                    doc /* Native input axis; Detector error component exposed as a scalar signal. (Optional); native type glue::optics::api::DetectorReadoutAxis; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute invalidValue : Real[0..1] {
                    doc /* Native input invalidValue; Fail-safe scalar returned when the detector readout is invalid. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                ref part detectorReadout : glueoptics::glue_optics::api::DetectorReadoutApi[1];
                action SetAxis { doc /* Native signature: void SetAxis( glue::optics::api::DetectorReadoutAxis axis ). Declaration only. */ }
                action SetInvalidValue_mm { doc /* Native signature: void SetInvalidValue_mm( double invalidValue_mm ). Declaration only. */ }
                action IsValid { doc /* Native signature: bool IsValid(). Declaration only. */ }
            }
            part def DetectorReadout :> GlueCore::OrderObject, glueoptics::glue_optics::api::DetectorReadoutApi {
                doc /* Native glue::optics::objects::DetectorReadout; src/glue/optics/objects/DetectorReadout.hpp. Glue object that exposes one calibrated detector/source measurement. */
                attribute sensorName : String[0..1] {
                    doc /* Native input sensorName; Detector name queried from the trace simulation. (Optional); native type string; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute sourceName : String[0..1] {
                    doc /* Native input sourceName; Source name queried from the trace simulation. (Optional); native type string; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute referencePosition : Real[0..*] ordered {
                    doc /* Native input referencePosition; Desired detector-plane position used to calculate control error. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute calibrationOffset : Real[0..*] ordered {
                    doc /* Native input calibrationOffset; Additive electronics/calibration offset applied to the optical centroid. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute minimumPower : Real[0..1] {
                    doc /* Native input minimumPower; Minimum positive relative power required for a valid readout. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part referenceReadout : glueoptics::glue_optics::api::DetectorReadoutApi[0..1];
                ref part traceSim : glueoptics::glue_optics::api::TraceResultsApi[1];
                action SetReferenceReadout { doc /* Native signature: void SetReferenceReadout( glue::optics::api::DetectorReadoutPtr referenceReadout ). Declaration only. */ }
                action SetSensorName { doc /* Native signature: void SetSensorName( std::string sensorName ). Declaration only. */ }
                action SetSourceName { doc /* Native signature: void SetSourceName( std::string sourceName ). Declaration only. */ }
                action SetReferencePosition_mm { doc /* Native signature: void SetReferencePosition_mm( const glue::optics::Vector2d& referencePosition_mm ). Declaration only. */ }
                action SetCalibrationOffset_mm { doc /* Native signature: void SetCalibrationOffset_mm( const glue::optics::Vector2d& calibrationOffset_mm ). Declaration only. */ }
                action SetMinimumPower { doc /* Native signature: void SetMinimumPower( double minimumPower ). Declaration only. */ }
                action GetCount { doc /* Native signature: int GetCount(). Declaration only. */ }
                action GetCentroid { doc /* Native signature: glue::optics::Vector2d GetCentroid(). Declaration only. */ }
            }
            part def TrackingReadout :> GlueCore::Object, glueoptics::glue_optics::api::TrackingReadoutApi {
                doc /* Native glue::optics::objects::TrackingReadout; src/glue/optics/objects/TrackingReadout.hpp. Resolve truth and measured target states into observer-relative telemetry. */
                ref part fieldSource : glueoptics::glue_optics::api::FieldSourceApi[0..1];
                ref part measuredState : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                ref part observerState : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                ref part truthState : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                action SetFieldSource { doc /* Native signature: void SetFieldSource( const glue::optics::api::FieldSourcePtr& fieldSource ). Declaration only. */ }
            }
            part def ImageFormationProbe :> GlueCore::OrderObject, glueoptics::glue_optics::api::ImageFormationApi {
                doc /* Native glue::optics::objects::ImageFormationProbe; src/glue/optics/objects/ImageFormationProbe.hpp. Glue object exposing one detector/source pair as image-formation state. */
                attribute sensorName : String[0..1] {
                    doc /* Native input sensorName; Detector name queried from the trace results. (Optional); native type string; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute sourceName : String[0..1] {
                    doc /* Native input sourceName; Source name queried from the trace results. (Optional); native type string; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute minimumPower : Real[0..1] {
                    doc /* Native input minimumPower; Minimum positive detected power required for a valid optical state. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute ifov : Real[0..1] {
                    doc /* Native input ifov; Optional downstream camera instantaneous field of view. (Optional); native type double; IO units rad. Native collection parser remains authoritative. */
                }
                attribute boresight : Real[0..*] ordered {
                    doc /* Native input boresight; Optional downstream camera azimuth/elevation projection center. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute imageRotation : Real[0..1] {
                    doc /* Native input imageRotation; Optional downstream image-plane rotation. (Optional); native type double; IO units rad. Native collection parser remains authoritative. */
                }
                ref part traceResults : glueoptics::glue_optics::api::TraceResultsApi[1];
                action SetSensorName { doc /* Native signature: void SetSensorName( const std::string& sensorName ). Declaration only. */ }
                action SetSourceName { doc /* Native signature: void SetSourceName( const std::string& sourceName ). Declaration only. */ }
                action SetMinimumPower { doc /* Native signature: void SetMinimumPower( double minimumPower ). Declaration only. */ }
                action SetProjection { doc /* Native signature: void SetProjection( const glue::optics::runtime::ImageProjectionState& projection ). Declaration only. */ }
            }
            part def TraceBundleWriter :> GlueCore::OrderObject {
                doc /* Native glue::optics::objects::TraceBundleWriter; src/glue/optics/objects/TraceBundleWriter.hpp. Glue object that writes a JSON trace-analysis bundle from a trace simulation. */
                attribute outputJsonPath : String[0..1] {
                    doc /* Native input outputJsonPath; Destination JSON file written by the trace bundle writer. (Optional); native type path; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute configurationPath : String[0..1] {
                    doc /* Native input configurationPath; Configuration file embedded verbatim in the result bundle. (Optional); native type string; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute softwareRevisions : String[0..*] ordered {
                    doc /* Native input softwareRevisions; Additional software revisions needed to reproduce the trace. (Optional); native type std::vector<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >, std::allocator<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > > >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute controlInputProvenance : String[0..*] ordered {
                    doc /* Native input controlInputProvenance; External sources or datasets that supplied control inputs. (Optional); native type std::vector<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >, std::allocator<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > > >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part traceSim : glueoptics::glue_optics::api::TraceResultsApi[1];
            }
            part def TraceRunWriter :> GlueCore::OrderObject {
                doc /* Native glue::optics::objects::TraceRunWriter; src/glue/optics/objects/TraceRunWriter.hpp. Glue object that exposes synchronized trace states to JSON and native HDF5 logging. */
                attribute outputJsonPath : String[0..1] {
                    doc /* Native input outputJsonPath; Destination schema-v3 trace-run JSON file. (Optional); native type path; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute runName : String[0..1] {
                    doc /* Native input runName; User-facing name stored in the trace-run metadata. (Optional); native type string; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute configurationPath : String[0..1] {
                    doc /* Native input configurationPath; Source configuration identifier stored in the trace-run metadata. (Optional); native type string; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute modelBuild : String[0..1] {
                    doc /* Native input modelBuild; Model or build identifier stored in the trace-run metadata. (Optional); native type string; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute softwareRevisions : String[0..*] ordered {
                    doc /* Native input softwareRevisions; Software component revisions needed to reproduce the run. (Optional); native type std::vector<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >, std::allocator<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > > >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute controlInputProvenance : String[0..*] ordered {
                    doc /* Native input controlInputProvenance; External sources or datasets that supplied control inputs. (Optional); native type std::vector<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >, std::allocator<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > > >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part traceSim : glueoptics::glue_optics::api::TraceResultsApi[1];
                ref part actuators : glueoptics::glue_optics::api::motion::ActuatorApi[0..*] ordered;
                ref part detectorReadouts : glueoptics::glue_optics::api::DetectorReadoutApi[0..*] ordered;
                ref part imageFormations : glueoptics::glue_optics::api::ImageFormationApi[0..*] ordered;
                ref part scalarSignals : glueoptics::glue_optics::api::control::ScalarSignalApi[0..*] ordered;
                ref part trackingReadouts : glueoptics::glue_optics::api::TrackingReadoutApi[0..*] ordered;
                action SetOutputJsonPath { doc /* Native signature: void SetOutputJsonPath( const std::filesystem::path& outputJsonPath ). Declaration only. */ }
                action SetScalarSignals { doc /* Native signature: void SetScalarSignals( std::vector<glue::optics::api::control::ScalarSignalPtr> signals ). Declaration only. */ }
                action SetActuators { doc /* Native signature: void SetActuators( std::vector<glue::optics::api::motion::ActuatorPtr> actuators ). Declaration only. */ }
                action SetDetectorReadouts { doc /* Native signature: void SetDetectorReadouts( std::vector<glue::optics::api::DetectorReadoutPtr> detectorReadouts ). Declaration only. */ }
                action SetImageFormations { doc /* Native signature: void SetImageFormations( std::vector<glue::optics::api::ImageFormationPtr> imageFormations ). Declaration only. */ }
                action SetTrackingReadouts { doc /* Native signature: void SetTrackingReadouts( std::vector<glue::optics::api::TrackingReadoutPtr> trackingReadouts ). Declaration only. */ }
            }
            part def TraceSim :> GlueCore::OrderObject, glueoptics::glue_optics::api::TraceResultsApi {
                doc /* Native glue::optics::objects::TraceSim; src/glue/optics/objects/TraceSim.hpp. Generic Glue trace model that composes a bench and one or more sources. */
                attribute segments : Integer[0..1] {
                    doc /* Native input segments; Maximum number of trace segments per source. (Optional); native type int; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute surfaceTolerance : Real[0..1] {
                    doc /* Native input surfaceTolerance; Minimum propagation and coincident-surface tolerance. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute enableTiming : Boolean[0..1] {
                    doc /* Native input enableTiming; Collect detailed native trace phase, source, optic, and detector timings. (Optional); native type bool; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part bench : glueoptics::glue_optics::api::BenchApi[1];
                ref part sources : glueoptics::glue_optics::api::SourceApi[1..*] ordered;
                action SetSegments { doc /* Native signature: void SetSegments( int segments ). Declaration only. */ }
                action SetSurfaceTolerance_mm { doc /* Native signature: void SetSurfaceTolerance_mm( double tolerance_mm ). Declaration only. */ }
                action SetTimingEnabled { doc /* Native signature: void SetTimingEnabled( bool enabled ). Declaration only. */ }
            }
            part def TrackStateProvider :> GlueCore::Object, glueoptics::glue_optics::api::SpatialStateProviderApi {
                doc /* Native glue::optics::objects::TrackStateProvider; src/glue/optics/objects/TrackStateProvider.hpp. Select one measured track as an optical spatial-state provider. */
                attribute trackId : Integer[1] {
                    doc /* Native input trackId; Canonical identifier selecting one measured track.; native type unsigned long; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part trackProvider : glueoptics::glue_optics::api::TrackProviderApi[1];
                action SetTrackId { doc /* Native signature: void SetTrackId( ::glue::UniqueID trackId ). Declaration only. */ }
            }
            part def FiniteRangeSource :> GlueCore::Object, glueoptics::glue_optics::api::FieldSourceApi, glueoptics::glue_optics::api::PreviewSourceApi {
                doc /* Native glue::optics::objects::FiniteRangeSource; src/glue/optics/objects/FiniteRangeSource.hpp. Finite-range ray source resolved from observer and target spatial states. */
                attribute sourcePlaneCenter : Real[0..*] ordered {
                    doc /* Native input sourcePlaneCenter; Center of the entrance-pupil sampling plane in source-frame coordinates. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute wavelength : Real[0..1] {
                    doc /* Native input wavelength; Finite-range source wavelength in nanometers. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute halfWidth : Real[0..1] {
                    doc /* Native input halfWidth; Radius of the circular entrance-pupil sample in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute size : Integer[0..*] ordered {
                    doc /* Native input size; Radial-ring and angular-sample counts for the finite-range bundle. (Optional); native type std::array<int, 2ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute totalPower : Real[0..1] {
                    doc /* Native input totalPower; Total relative power divided among finite-range seed rays. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute ignoreOptics : String[0..*] ordered {
                    doc /* Native input ignoreOptics; Optic names ignored by the finite-range source during tracing. (Optional); native type std::vector<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >, std::allocator<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > > >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                ref part rootFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[0..1];
                ref part sourceFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                ref part targetState : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                action SetSourcePlaneCenter_mm { doc /* Native signature: void SetSourcePlaneCenter_mm( const glue::optics::Vector3d& sourcePlaneCenter_mm ). Declaration only. */ }
                action SetHalfWidth_mm { doc /* Native signature: void SetHalfWidth_mm( double halfWidth_mm ). Declaration only. */ }
                action SetSize { doc /* Native signature: void SetSize( const std::array<int, 2>& size ). Declaration only. */ }
                action GetTargetPosition_mm { doc /* Native signature: std::optional<glue::optics::Vector3d> GetTargetPosition_mm(). Declaration only. */ }
                action GetSourceDirection { doc /* Native signature: std::optional<glue::optics::Vector3d> GetSourceDirection(). Declaration only. */ }
            }
            part def FramedSource :> GlueCore::Object, glueoptics::glue_optics::api::SourceApi, glueoptics::glue_optics::api::PupilSampledSourceApi, glueoptics::glue_optics::api::PreviewSourceApi {
                doc /* Native glue::optics::objects::FramedSource; src/glue/optics/objects/FramedSource.hpp. Resolves a referenced source bundle from a component frame into a root tracing frame. */
                ref part rootFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                ref part source : glueoptics::glue_optics::api::SourceApi[1];
                ref part sourceFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
            }
            part def GaussianSource :> GlueCore::Object, glueoptics::glue_optics::api::SourceApi, glueoptics::glue_optics::api::PreviewSourceApi {
                doc /* Native glue::optics::objects::GaussianSource; src/glue/optics/objects/GaussianSource.hpp. Glue wrapper for a native Gaussian beam source. */
                attribute wavelength_nm : Real[0..1] {
                    doc /* Native input wavelength_nm; Source wavelength in nanometers. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute source_mm : Real[0..*] ordered {
                    doc /* Native input source_mm; Source origin in millimeters. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute direction : Real[0..*] ordered {
                    doc /* Native input direction; Source propagation direction. (Optional); native type LinAlg::Vector<double, 3ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute apertureRadius_mm : Real[0..1] {
                    doc /* Native input apertureRadius_mm; Radius of the sampled Gaussian source aperture in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute waistRadius_mm : Real[0..1] {
                    doc /* Native input waistRadius_mm; 1/e^2 Gaussian intensity radius in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute size : Integer[0..*] ordered {
                    doc /* Native input size; Gaussian radial and angular seed counts. (Optional); native type std::array<int, 2ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute focalLen_mm : Real[0..1] {
                    doc /* Native input focalLen_mm; Source focal length in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute totalPower : Real[0..1] {
                    doc /* Native input totalPower; Relative total power assigned to the Gaussian seed bundle. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute ignoreOptics : String[0..*] ordered {
                    doc /* Native input ignoreOptics; Optic names ignored by this source during tracing. (Optional); native type std::vector<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >, std::allocator<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > > >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                action SetSource_mm { doc /* Native signature: void SetSource_mm( const glue::optics::Vector3d& source_mm ). Declaration only. */ }
                action SetDirection { doc /* Native signature: void SetDirection( const glue::optics::Vector3d& direction ). Declaration only. */ }
                action SetApertureRadius_mm { doc /* Native signature: void SetApertureRadius_mm( double apertureRadius_mm ). Declaration only. */ }
                action SetWaistRadius_mm { doc /* Native signature: void SetWaistRadius_mm( double waistRadius_mm ). Declaration only. */ }
                action SetSize { doc /* Native signature: void SetSize( const std::array<int, 2>& size ). Declaration only. */ }
                action SetTotalPower { doc /* Native signature: void SetTotalPower( double totalPower ). Declaration only. */ }
            }
            part def GeometricSource :> GlueCore::Object, glueoptics::glue_optics::api::SourceApi, glueoptics::glue_optics::api::PreviewSourceApi {
                doc /* Native glue::optics::objects::GeometricSource; src/glue/optics/objects/GeometricSource.hpp. Glue wrapper for a general point or elliptical geometric source. */
                attribute wavelength : Real[0..1] {
                    doc /* Native input wavelength; Source wavelength in nanometers. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute center : Real[0..*] ordered {
                    doc /* Native input center; Source placement center in millimeters. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute rotation : Real[0..*] ordered {
                    doc /* Native input rotation; Source Euler rotation in degrees. (Optional); native type LinAlg::Vector<double, 3ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute halfWidth : Real[0..*] ordered {
                    doc /* Native input halfWidth; Elliptical X/Y half-widths; both zero select a point source. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute innerHalfWidth : Real[0..*] ordered {
                    doc /* Native input innerHalfWidth; Optional excluded inner ellipse X/Y half-widths. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute rayCount : Integer[0..1] {
                    doc /* Native input rayCount; Number of deterministic seed rays. (Optional); native type int; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute totalPower : Real[0..1] {
                    doc /* Native input totalPower; Total power divided equally among the seed rays. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute angularDistribution : String[0..1] {
                    doc /* Native input angularDistribution; Collimated, Imaging, UniformCone, Cosine, or Gaussian. (Optional); native type glue::optics::runtime::AngularDistribution; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute sourceDistance : Real[0..1] {
                    doc /* Native input sourceDistance; Signed local-Z distance from an imaging point to the source plane. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute sourceOffset : Real[0..*] ordered {
                    doc /* Native input sourceOffset; Local X/Y coordinates of the apparent imaging point. (Optional); native type LinAlg::Vector<double, 2ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute directionCosines : Real[0..*] ordered {
                    doc /* Native input directionCosines; Local X/Y direction cosines for collimated rays. (Optional); native type LinAlg::Vector<double, 2ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute coneHalfAngle : Real[0..1] {
                    doc /* Native input coneHalfAngle; Uniform-cone semi-angle in degrees. (Optional); native type double; IO units rad. Native collection parser remains authoritative. */
                }
                attribute cosineExponent : Real[0..1] {
                    doc /* Native input cosineExponent; Exponent of the rotationally symmetric cosine distribution. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute gaussianCoefficients : Real[0..*] ordered {
                    doc /* Native input gaussianCoefficients; Gaussian X/Y direction-cosine coefficients. (Optional); native type LinAlg::Vector<double, 2ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute ignoreOptics : String[0..*] ordered {
                    doc /* Native input ignoreOptics; Optic names ignored by this source during tracing. (Optional); native type std::vector<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >, std::allocator<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > > >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
            }
            part def SteeredSource :> GlueCore::Object, glueoptics::glue_optics::api::SourceApi, glueoptics::glue_optics::api::PupilSampledSourceApi, glueoptics::glue_optics::api::PreviewSourceApi {
                doc /* Native glue::optics::objects::SteeredSource; src/glue/optics/objects/SteeredSource.hpp. Rotates a referenced source bundle about a configurable pointing pivot. */
                attribute angles : Real[0..*] ordered {
                    doc /* Native input angles; Static X/Y source-pointing angles used when actuators are absent. (Optional); native type LinAlg::Vector<double, 2ul>; IO units rad. Native collection parser remains authoritative. */
                }
                attribute pivot : Real[0..*] ordered {
                    doc /* Native input pivot; Fixed optical-bench point about which the source bundle rotates. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                ref part source : glueoptics::glue_optics::api::SourceApi[1];
                ref part xActuator : glueoptics::glue_optics::api::motion::ActuatorApi[0..1];
                ref part yActuator : glueoptics::glue_optics::api::motion::ActuatorApi[0..1];
                action SetAngles_deg { doc /* Native signature: void SetAngles_deg( const glue::optics::Vector2d& angles_deg ). Declaration only. */ }
                action SetPivot_mm { doc /* Native signature: void SetPivot_mm( const glue::optics::Vector3d& pivot_mm ). Declaration only. */ }
                action SetActuators { doc /* Native signature: void SetActuators( const glue::optics::api::motion::ActuatorPtr& xActuator , const glue::optics::api::motion::ActuatorPtr& yActuator ). Declaration only. */ }
                action GetAngles_deg { doc /* Native signature: glue::optics::Vector2d GetAngles_deg(). Declaration only. */ }
            }
            part def TopHatSource :> GlueCore::Object, glueoptics::glue_optics::api::SourceApi, glueoptics::glue_optics::api::PupilSampledSourceApi, glueoptics::glue_optics::api::PreviewSourceApi {
                doc /* Native glue::optics::objects::TopHatSource; src/glue/optics/objects/TopHatSource.hpp. Glue wrapper for a native top-hat beam source. */
                attribute wavelength : Real[0..1] {
                    doc /* Native input wavelength; Source wavelength in nanometers. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute source : Real[0..*] ordered {
                    doc /* Native input source; Source origin in millimeters. (Optional); native type LinAlg::Vector<double, 3ul>; IO units m. Native collection parser remains authoritative. */
                }
                attribute direction : Real[0..*] ordered {
                    doc /* Native input direction; Source propagation direction. (Optional); native type LinAlg::Vector<double, 3ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute halfWidth : Real[0..1] {
                    doc /* Native input halfWidth; Half-width of the top-hat footprint in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute size : Integer[0..*] ordered {
                    doc /* Native input size; Top-hat radial and angular seed counts. (Optional); native type std::array<int, 2ul>; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                attribute focalLen : Real[0..1] {
                    doc /* Native input focalLen; Source focal length in millimeters. (Optional); native type double; IO units m. Native collection parser remains authoritative. */
                }
                attribute ignoreOptics : String[0..*] ordered {
                    doc /* Native input ignoreOptics; Optic names ignored by this source during tracing. (Optional); native type std::vector<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >, std::allocator<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > > >; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
                }
                action SetSource_mm { doc /* Native signature: void SetSource_mm( const glue::optics::Vector3d& source_mm ). Declaration only. */ }
                action SetDirection { doc /* Native signature: void SetDirection( const glue::optics::Vector3d& direction ). Declaration only. */ }
                action SetHalfWidth_mm { doc /* Native signature: void SetHalfWidth_mm( double half_width_mm ). Declaration only. */ }
                action SetSize { doc /* Native signature: void SetSize( const std::array<int, 2>& size ). Declaration only. */ }
            }
            part def GaussianEmitter :> GlueCore::OrderObject, glueoptics::glue_optics::api::GaussianEmissionSourceApi {
                doc /* Native glue::optics::objects::GaussianEmitter; src/glue/optics/objects/GaussianEmitter.hpp. One physical scalar TEM00 prescription and immutable emission-port publication. Owns wavelength, physical aperture power, waist, signed waist-to-port distance, phase and applied platform pose. Positive distance means diverging curvature in native +ikW convention. Numerical crops lose represented power; no renormalization. */
                attribute wavelength : Real[1] {
                    doc /* Native input wavelength; Physical source wavelength. IO units m. No value is assigned by this catalog. */
                }
                attribute power : Real[1] {
                    doc /* Native input power; Watts through the fixed physical emission aperture; independent of numerical crop. IO units W. No value is assigned by this catalog. */
                }
                attribute waistRadius : Real[1] {
                    doc /* Native input waistRadius; Minimum 1/e field radius of the TEM00 Gaussian, at its waist. IO units m. No value is assigned by this catalog. */
                }
                attribute portDistanceFromWaist : Real[0..1] {
                    doc /* Native input portDistanceFromWaist; Signed waist-to-port distance; positive diverges, negative converges for native +ikW phase. (Optional) IO units m. No value is assigned by this catalog. */
                }
                attribute apertureRadius : Real[1] {
                    doc /* Native input apertureRadius; Fixed physical circular emission aperture radius. IO units m. No value is assigned by this catalog. */
                }
                attribute phase : Real[0..1] {
                    doc /* Native input phase; Phase at the emission-port center; not a fitted propagation piston. (Optional) IO units rad. No value is assigned by this catalog. */
                }
                attribute coherenceIdentity : String[0..1] {
                    doc /* Native input coherenceIdentity; Declared coherence identity; defaults to this physical emitter's native name. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                ref part emissionPort : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                action Initialize {
                    doc /* Native void Initialize() override. Declaration only; native Glue owns behavior. */
                }
                action Update {
                    doc /* Native void Update() override. Declaration only; native Glue owns behavior. */
                }
            }
            part def DetectorGeometry :> GlueCore::OrderObject, glueoptics::glue_optics::api::DetectorGeometrySourceApi {
                doc /* Native glue::optics::objects::DetectorGeometry; src/glue/optics/objects/DetectorGeometry.hpp. One physical rectangular pixel array and applied sensor pose. Pixel geometry/calibration identities are strings, not file resources. Electronics, exposure and noise remain in DetectorGeometryCore. */
                attribute columns : Integer[0..1] {
                    doc /* Native input columns; Physical pixel columns along sensor-local +X. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute rows : Integer[0..1] {
                    doc /* Native input rows; Physical pixel rows along sensor-local +Y. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute pitchX : Real[0..1] {
                    doc /* Native input pitchX; Physical pixel pitch along sensor-local +X. (Optional) IO units m. No value is assigned by this catalog. */
                }
                attribute pitchY : Real[0..1] {
                    doc /* Native input pitchY; Physical pixel pitch along sensor-local +Y. (Optional) IO units m. No value is assigned by this catalog. */
                }
                attribute activeCenter : Real[0..*] ordered {
                    doc /* Native input activeCenter; Pixel rectangle center in sensor-local readout axes. (Optional) IO units m. No value is assigned by this catalog. */
                }
                attribute geometryRevision : String[0..1] {
                    doc /* Native input geometryRevision; Physical geometry revision identity. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute pixelCalibrationIdentity : String[0..1] {
                    doc /* Native input pixelCalibrationIdentity; Optional measured pixel-geometry calibration identity; electronics remain in DetectorCore. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                ref part sensorFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                action Initialize {
                    doc /* Native void Initialize() override. Declaration only; native Glue owns behavior. */
                }
                action Update {
                    doc /* Native void Update() override. Declaration only; native Glue owns behavior. */
                }
            }
            part def GaussianRayEmission :> GlueCore::Object, glueoptics::glue_optics::api::SourceApi, glueoptics::glue_optics::api::PreviewSourceApi {
                doc /* Native glue::optics::objects::GaussianRayEmission; src/glue/optics/objects/GaussianRayEmission.hpp. Numerical geometric reader of GaussianEmitter. Owns ray quadrature only; no independent power, wavelength, curvature, physical aperture or pose. Ray weights sum to physical port power in watts. */
                attribute radialSamples : Integer[0..1] {
                    doc /* Native input radialSamples; Gaussian-CDF radial quadrature count. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute angularSamples : Integer[0..1] {
                    doc /* Native input angularSamples; Azimuthal quadrature count per ring. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute ignoreOptics : String[0..*] ordered {
                    doc /* Native input ignoreOptics; Optical identities ignored by this numerical trace view. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                ref part emitter : glueoptics::glue_optics::api::GaussianEmissionSourceApi[1];
                ref part rootFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
            }
            part def DetectorGeometryElement :> GlueCore::Object, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::objects::DetectorGeometryElement; src/glue/optics/objects/DetectorGeometryElement.hpp. Numerical ideal geometric acceptance/readout using one DetectorGeometry publication. Shares pixel count, rectangular aperture and pose. Geometric ray weights do not create physical ADC counts. */
                ref part geometry : glueoptics::glue_optics::api::DetectorGeometrySourceApi[1];
                ref part rootFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
            }
        }
    }
    package glue_optics_models {
        part def PlatformStateProvider :> GlueCore::Object, glueoptics::glue_optics::api::SpatialStateProviderApi {
            doc /* Native glue::optics::integrations::models::PlatformStateProvider; src/glue/optics/integrations/models/PlatformStateProvider.hpp. Adapts a Glue Models platform pose to the Glue Optics spatial-state API. */
            ref part platform : gluemodels::Api::platform::ModelsPlatformApi[1];
            action SetPlatform { doc /* Native signature: void SetPlatform( const std::shared_ptr<::glue::models::api::Platform>& platform ). Declaration only. */ }
        }
        part def SimpleIrImageFormationAdapter :> GlueCore::OrderObject, gluemodels::Sensor::camera::effects::ModelsSimpleIrFrameEffectApi, glueoptics::glue_optics::api::DetectorReadoutApi {
            doc /* Native glue::optics::integrations::models::SimpleIrImageFormationAdapter; src/glue/optics/integrations/models/SimpleIrImageFormationAdapter.hpp. Applies ray-derived image formation to a Glue Models SimpleIr frame. */
            attribute minimumImagePower : Real[0..1] {
                doc /* Native input minimumImagePower; Minimum integrated post-effect image value required for a valid centroid metric. (Optional); native type double; IO units unitless/native custom syntax. Native collection parser remains authoritative. */
            }
            ref part camera : gluemodels::Api::sensor::ModelsCameraApi[1];
            ref part imageFormation : glueoptics::glue_optics::api::ImageFormationApi[1];
            action ApplyFrameEffect { doc /* Native signature: void ApplyFrameEffect( cv::Mat& image ). Declaration only. */ }
            action SetImageFormation { doc /* Native signature: void SetImageFormation( glue::optics::api::ImageFormationPtr imageFormation ). Declaration only. */ }
            action SetCamera { doc /* Native signature: void SetCamera( std::shared_ptr<::glue::models::api::sensor::Camera> camera ). Declaration only. */ }
            action SetMinimumImagePower { doc /* Native signature: void SetMinimumImagePower( double minimumImagePower ). Declaration only. */ }
        }
        part def TrackSensorAdapter :> GlueCore::Object, glueoptics::glue_optics::api::TrackProviderApi {
            doc /* Native glue::optics::integrations::models::TrackSensorAdapter; src/glue/optics/integrations/models/TrackSensorAdapter.hpp. Adapt a Glue Models measured ECEF track picture to the Glue Optics track API. */
            ref part trackSensor : gluemodels::Api::sensor::ModelsTrackSensorApi[1];
            action SetTrackSensor { doc /* Native signature: void SetTrackSensor( const std::shared_ptr<::glue::models::api::sensor::TrackSensor>& trackSensor ). Declaration only. */ }
        }
    }
    package OpticsApi {
        abstract part def LensSettingsSource {
            doc /* Native API/value: src/glue/models/api/optics/LensSettings.hpp. No Glue lifecycle or physical component instance is introduced. */
            action GetLensSettings {
                doc /* Native C++: virtual std::shared_ptr<const LensSettingsFrame> GetLensSettings() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : LensSettingsFrame;
            }
        }
        abstract part def OpticalCalibrationSource {
            doc /* Native API/value: src/glue/models/api/optics/OpticalCalibration.hpp. No Glue lifecycle or physical component instance is introduced. */
            action GetOpticalCalibrationFrame {
                doc /* Native C++: virtual std::shared_ptr<const OpticalCalibrationFrame> GetOpticalCalibrationFrame() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : OpticalCalibrationFrame;
            }
        }
        abstract part def SpectralResponse {
            doc /* Native API/value: src/glue/models/api/optics/SpectralResponse.hpp. No Glue lifecycle or physical component instance is introduced. */
            doc /* Immutable scalar response. Each FieldSource retains its own wavelength. Coating intensity data does not establish measured complex phase. Fixed scalar, s or p response and declared angular envelope; no vector-polarization coupling. */
            action Evaluate {
                doc /* Native C++: virtual SpectralCoefficients Evaluate(double wavelength_nm, double incidenceAngle_rad, double coneHalfAngle_rad=0) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute wavelength_nm : Real;
                in attribute incidenceAngle_rad : Real;
                in attribute coneHalfAngle_rad : Real;
                out item result : SpectralCoefficients;
            }
            action EvaluateAtPort {
                doc /* Native C++: virtual SpectralCoefficients EvaluateAtPort(unsigned inputPort, double wavelength_nm, double incidenceAngle_rad, double coneHalfAngle_rad=0) const. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute inputPort : Integer;
                in attribute wavelength_nm : Real;
                in attribute incidenceAngle_rad : Real;
                in attribute coneHalfAngle_rad : Real;
                out item result : SpectralCoefficients;
            }
            action IsAngleInvariantAtPort {
                doc /* Native C++: virtual bool IsAngleInvariantAtPort(unsigned inputPort) const. Coefficients are angle independent only inside the provider's declared cone. EvaluateAtPort still validates that entire cone. */
                in attribute inputPort : Integer;
                out attribute result : Boolean;
            }
        }
        abstract part def Dichroic {
            doc /* Native API/value: src/glue/models/api/optics/Dichroic.hpp. No Glue lifecycle or physical component instance is introduced. */
            doc /* Four reciprocal physical ports in unfolded local axes: transmission 0<->1 and 2<->3; reflection 0<->3 and 1<->2. Independent wavelengths remain separate fields even when sharing a physical output port; coherent same-wavelength mixing is explicitly unsupported. */
            action GetInputCount {
                doc /* Native C++: virtual std::size_t GetInputCount() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out attribute result : Integer;
            }
            action GetInput {
                doc /* Native C++: virtual std::shared_ptr<FieldSource> GetInput(std::size_t index) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute index : Integer;
                out item result : ApiValue;
            }
            action GetInputPort {
                doc /* Native C++: virtual unsigned GetInputPort(std::size_t index) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute index : Integer;
                out attribute result : Integer;
            }
            action Coefficients {
                doc /* Native C++: virtual SpectralCoefficients Coefficients(std::size_t index) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute index : Integer;
                out item result : SpectralCoefficients;
            }
            action BranchFor {
                doc /* Native C++: virtual DichroicBranch BranchFor(std::size_t index, unsigned outputPort) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute index : Integer;
                in attribute outputPort : Integer;
                out item result : ApiValue;
            }
        }
        abstract part def ThermalMaterial {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMaterial.hpp. No Glue lifecycle or physical component instance is introduced. */
            action Evaluate {
                doc /* Native C++: virtual ThermalMaterialProperties Evaluate(double wavelength_nm) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute wavelength_nm : Real;
                out item result : ThermalMaterialProperties;
            }
            action GetMaterialRevision {
                doc /* Native C++: virtual std::uint64_t GetMaterialRevision() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out attribute result : Integer;
            }
        }
        abstract part def PrescribedFlow {
            doc /* Native API/value: src/glue/models/api/optics/ThermalFlow.hpp. No Glue lifecycle or physical component instance is introduced. */
            doc /* Physical transverse airflow in the thermal medium frame, independent of phase-screen displacement; evaluation never advances state. */
            action VelocityAt {
                doc /* Native C++: virtual std::array<double,2> VelocityAt(double time_s, std::size_t layer) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute time_s : Real;
                in attribute layer : Integer;
                out item result : ApiValue;
            }
        }
        abstract part def ThermalDepositMapping {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. No Glue lifecycle or physical component instance is introduced. */
            action GetDomain {
                doc /* Native C++: virtual std::shared_ptr<const ThermalDomainSpec> GetDomain() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ThermalDomainSpec;
            }
            action GetBeamGrid {
                doc /* Native C++: virtual GridSpec GetBeamGrid() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ApiValue;
            }
            action Identity {
                doc /* Native C++: virtual std::string Identity() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out attribute result : String;
            }
        }
        part def AlignedThermalMapping :> ThermalDepositMapping {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. No Glue lifecycle or physical component instance is introduced. */
            ref item domain : ThermalDomainSpec;
            item beamGrid : ApiValue;
            attribute layer : Integer {
                doc /* Zero-based medium layer. */
            }
            attribute firstColumn : Integer {
                doc /* Exact crop offset in thermal cells. */
            }
            attribute firstRow : Integer {
                doc /* Exact crop offset in thermal cells. */
            }
        }
        abstract part def ThermalDepositSource {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. No Glue lifecycle or physical component instance is introduced. */
            action GetThermalDepositFrame {
                doc /* Native C++: virtual std::shared_ptr<const ThermalDepositFrame> GetThermalDepositFrame() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ThermalDepositFrame;
            }
        }
        abstract part def ThermalSourceProvider {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. No Glue lifecycle or physical component instance is introduced. */
            action GetSealedSourceFrame {
                doc /* Native C++: virtual std::shared_ptr<const ThermalSourceFrame> GetSealedSourceFrame() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ThermalSourceFrame;
            }
        }
        abstract part def ThermalMedium {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. No Glue lifecycle or physical component instance is introduced. */
            doc /* Shared physical heat owner. Passive reads and optical mapping never advance temperature. Update advances the previous sealed source; source sealing is an explicit end-of-tick operation. Optical and thermal backends share one execution context. Diagnostic ReadTemperatureLayer explicitly downloads, unlike ordinary evolution. */
            action GetThermalDomain {
                doc /* Native C++: virtual std::shared_ptr<const ThermalDomainSpec> GetThermalDomain() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ThermalDomainSpec;
            }
            action GetThermalFrame {
                doc /* Native C++: virtual std::shared_ptr<const ThermalFrame> GetThermalFrame() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ThermalFrame;
            }
            action GetComputeBackend {
                doc /* Native C++: virtual std::shared_ptr<ComputeBackend> GetComputeBackend() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ApiValue;
            }
            action GetThermalBackend {
                doc /* Native C++: virtual std::shared_ptr<ThermalComputeBackend> GetThermalBackend() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ApiValue;
            }
            action GetMaterialProperties {
                doc /* Native C++: virtual ThermalMaterialProperties GetMaterialProperties(std::size_t layer, double wavelength_nm) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute layer : Integer;
                in attribute wavelength_nm : Real;
                out item result : ThermalMaterialProperties;
            }
            action ValidateMapping {
                doc /* Native C++: virtual void ValidateMapping(const ThermalDepositMapping& mapping) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
            }
            action ApplyOpticalMapping {
                doc /* Native C++: virtual ThermalSliceAudit ApplyOpticalMapping(const ThermalFrame& frame, const ThermalDepositMapping& mapping, const ComplexField2D& input, ComplexField2D& output, RealField2D& deposition, double amplitudeTransmission, double phasePerKelvin, double heatingPerIrradiance_m_inv, double thickness_m) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ThermalSliceAudit;
            }
            action AllocateHeatingPayload {
                doc /* Native C++: virtual std::shared_ptr<ThermalSourcePayload> AllocateHeatingPayload() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ThermalSourcePayload;
            }
            action ClearHeatingPayload {
                doc /* Native C++: virtual void ClearHeatingPayload(ThermalSourcePayload& payload) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
            }
            action AccumulateHeating {
                doc /* Native C++: virtual void AccumulateHeating(ThermalSourcePayload& payload, const ThermalDepositFrame& contribution) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
            }
            action HeatingPower_W {
                doc /* Native C++: virtual double HeatingPower_W(const ThermalSourcePayload& payload) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out attribute result : Real;
            }
            action SealHeatSource {
                doc /* Native C++: virtual void SealHeatSource(std::shared_ptr<const ThermalSourceFrame> source) = 0. Non-executable interface signature; physics executes only in native Glue models. */
            }
            action ReadTemperatureLayer {
                doc /* Native C++: virtual std::vector<float> ReadTemperatureLayer(std::size_t layer) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute layer : Integer;
                out item result : ApiValue;
            }
        }
        abstract part def ThermalView {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. No Glue lifecycle or physical component instance is introduced. */
            action Configure {
                doc /* Native C++: virtual void Configure(const GridSpec& grid) = 0. Non-executable interface signature; physics executes only in native Glue models. */
            }
            action GetMedium {
                doc /* Native C++: virtual std::shared_ptr<ThermalMedium> GetMedium() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ApiValue;
            }
            action GetMapping {
                doc /* Native C++: virtual std::shared_ptr<const ThermalDepositMapping> GetMapping() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out item result : ApiValue;
            }
            action GetThickness_m {
                doc /* Native C++: virtual double GetThickness_m() const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                out attribute result : Real;
            }
            action GetMaterialProperties {
                doc /* Native C++: virtual ThermalMaterialProperties GetMaterialProperties(double wavelength_nm) const = 0. Non-executable interface signature; physics executes only in native Glue models. */
                in attribute wavelength_nm : Real;
                out item result : ThermalMaterialProperties;
            }
        }
        abstract part def PhaseRealization {
            doc /* Native interface: src/glue/models/api/optics/PhaseRealization.hpp */
            action GetDomainGrid {
                doc /* Native C++ signature: virtual GridSpec GetDomainGrid() const=0; source src/glue/models/api/optics/PhaseRealization.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetComputeBackend {
                doc /* Native C++ signature: virtual std::shared_ptr<ComputeBackend> GetComputeBackend() const=0; source src/glue/models/api/optics/PhaseRealization.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetReferenceWavelength_nm {
                doc /* Native C++ signature: virtual double GetReferenceWavelength_nm() const=0; source src/glue/models/api/optics/PhaseRealization.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetSampleTime_s {
                doc /* Native C++ signature: virtual double GetSampleTime_s() const=0; source src/glue/models/api/optics/PhaseRealization.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetStateGeneration {
                doc /* Native C++ signature: virtual std::uint64_t GetStateGeneration() const=0; source src/glue/models/api/optics/PhaseRealization.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Integer;
            }
            action GetDisplacement_m {
                doc /* Native C++ signature: virtual ScreenPosition GetDisplacement_m() const=0; source src/glue/models/api/optics/PhaseRealization.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action CopyPhaseView {
                doc /* Native C++ signature: virtual void CopyPhaseView(ComplexField2D& target,std::size_t firstColumn,std::size_t firstRow) const=0; source src/glue/models/api/optics/PhaseRealization.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action ValidatePhaseView {
                doc /* Native C++ signature: virtual void ValidatePhaseView(const GridSpec& view,std::size_t firstColumn,std::size_t firstRow) const=0; source src/glue/models/api/optics/PhaseRealization.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action ApplyPhaseView {
                doc /* Native C++ signature: virtual void ApplyPhaseView(ComplexField2D& field,std::size_t firstColumn, std::size_t firstRow,double wavelength_nm) const=0; source src/glue/models/api/optics/PhaseRealization.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
        }
        abstract part def PhasePerturbation {
            doc /* Native interface: src/glue/models/api/optics/PhasePerturbation.hpp */
            action Configure {
                doc /* Native C++ signature: virtual void Configure( const Api::Optics::GridSpec & grid ); source src/glue/models/api/optics/PhasePerturbation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action GetGrid {
                doc /* Native C++ signature: virtual GridSpec GetGrid() const; source src/glue/models/api/optics/PhasePerturbation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetReferenceWavelength_nm {
                doc /* Native C++ signature: virtual double GetReferenceWavelength_nm() const; source src/glue/models/api/optics/PhasePerturbation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetSampleTime_s {
                doc /* Native C++ signature: virtual double GetSampleTime_s() const; source src/glue/models/api/optics/PhasePerturbation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action HasLogAmplitude {
                doc /* Native C++ signature: virtual bool HasLogAmplitude() const; source src/glue/models/api/optics/PhasePerturbation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Boolean;
            }
            action GetNumLayers {
                doc /* Native C++ signature: virtual std::size_t GetNumLayers() const; source src/glue/models/api/optics/PhasePerturbation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Integer;
            }
            action GetLayerDz {
                doc /* Native C++ signature: virtual double GetLayerDz( std::size_t layerIndex ) const; source src/glue/models/api/optics/PhasePerturbation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetPhaseLayer {
                doc /* Native C++ signature: virtual std::vector<float> GetPhaseLayer( std::size_t layerIndex ) const; source src/glue/models/api/optics/PhasePerturbation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetLogAmplitudeLayer {
                doc /* Native C++ signature: virtual std::vector<float> GetLogAmplitudeLayer( std::size_t layerIndex ) const; source src/glue/models/api/optics/PhasePerturbation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action ApplyToField {
                doc /* Native C++ signature: virtual void ApplyToField( ComplexField2D & field , double wavelength_nm ) const; source src/glue/models/api/optics/PhasePerturbation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
        }
        abstract part def FftSolver {
            doc /* Native interface: src/glue/models/api/optics/FftSolver.hpp */
            action GetBackend {
                doc /* Native C++ signature: virtual std::shared_ptr<ComputeBackend> GetBackend() const; source src/glue/models/api/optics/FftSolver.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action Fft2C2CInPlace {
                doc /* Native C++ signature: virtual void Fft2C2CInPlace( std::complex<float>* data, std::size_t numSamplesX, std::size_t numSamplesY, bool inverse, bool normalizeIFFT ) const; source src/glue/models/api/optics/FftSolver.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action Fftshift2InPlace {
                doc /* Native C++ signature: virtual void Fftshift2InPlace( std::complex<float>* data, std::size_t numSamplesX, std::size_t numSamplesY ) const; source src/glue/models/api/optics/FftSolver.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action Ifftshift2InPlace {
                doc /* Native C++ signature: virtual void Ifftshift2InPlace( std::complex<float>* data, std::size_t numSamplesX, std::size_t numSamplesY ) const; source src/glue/models/api/optics/FftSolver.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action RegisterField {
                doc /* Native C++ signature: virtual FftBufferId RegisterField(ComplexField2D& field); source src/glue/models/api/optics/FftSolver.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action ExecuteFft2C2C {
                doc /* Native C++ signature: virtual void ExecuteFft2C2C(FftBufferId id, bool inverse, bool normalize); source src/glue/models/api/optics/FftSolver.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action UnregisterField {
                doc /* Native C++ signature: virtual void UnregisterField(FftBufferId id); source src/glue/models/api/optics/FftSolver.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
        }
        abstract part def SlopeSensor {
            doc /* Native interface: src/glue/models/api/optics/WavefrontSensor.hpp */
            port slopesOut : SlopePort;
            action GetSlopeMeasurement {
                doc /* Native C++ signature: virtual std::shared_ptr<const SlopeMeasurement> GetSlopeMeasurement() const = 0; source src/glue/models/api/optics/WavefrontSensor.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        abstract part def FieldMetricSource {
            doc /* Native interface: src/glue/models/api/optics/FieldMetrics.hpp */
            port metricsOut : MetricsPort;
            action GetFieldMetrics {
                doc /* Native C++ signature: virtual std::shared_ptr<const FieldMetricReading> GetFieldMetrics() const=0; source src/glue/models/api/optics/FieldMetrics.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        abstract part def OpticalExposureSource {
            doc /* Native interface: src/glue/models/api/optics/OpticalExposureSource.hpp */
            action GetOpticalExposure {
                doc /* Native C++ signature: virtual std::shared_ptr<const OpticalExposure> GetOpticalExposure() const; source src/glue/models/api/optics/OpticalExposureSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        abstract part def MeasurementAuditSource {
            doc /* Native interface: src/glue/models/api/optics/ExposureAudit.hpp */
            action GetMeasurementAudit {
                doc /* Native C++ signature: virtual std::shared_ptr<const MeasurementAuditReading> GetMeasurementAudit() const=0; source src/glue/models/api/optics/ExposureAudit.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        abstract part def WavefrontAuditSource {
            doc /* Native interface: src/glue/models/api/optics/ExposureAudit.hpp */
            action GetWavefrontAudit {
                doc /* Native C++ signature: virtual std::shared_ptr<const WavefrontAuditReading> GetWavefrontAudit() const=0; source src/glue/models/api/optics/ExposureAudit.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        abstract part def CentroidPrescriptionSource {
            doc /* Native interface: src/glue/models/api/optics/ExposureAudit.hpp */
            action GetCentroidPrescription {
                doc /* Native C++ signature: virtual CentroidPrescription GetCentroidPrescription() const=0; source src/glue/models/api/optics/ExposureAudit.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        abstract part def FieldSourceApi {
            doc /* Raw C++ Api::Optics::FieldSource; src/glue/models/api/optics/FieldSource.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def LaserSourceApi :> FieldSourceApi {
            doc /* Raw C++ Api::Optics::LaserSource; src/glue/models/api/optics/LaserSource.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def BeamPropagationApi :> FieldSourceApi {
            doc /* Raw C++ Api::Optics::BeamPropagation; src/glue/models/api/optics/BeamPropagation.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def CameraModelApi :> OpticalExposureSource {
            doc /* Raw C++ Api::Optics::CameraModel; src/glue/models/api/optics/CameraModel.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def DetectorCoreApi {
            doc /* Raw C++ Api::Optics::DetectorCore; src/glue/models/api/optics/DetectorCore.hpp. No native instance is constructed for this API contract. */
            action ExpectedResponse {
                doc /* Native C++ virtual DetectorExpectedResponse ExpectedResponse(const SampledPlane2D&, double exposure_s, double electronsPerIrradiance, double timestamp_s, double maximumAllowedMeanBiasAdu=1e-3) const; Calibration-only continuous expected ADC response; never a stochastic CameraFrame. Declaration only. */
                out item result : ApiValue;
            }
        }
        abstract part def LensletGeometryApi {
            doc /* Raw C++ Api::Optics::LensletGeometry; src/glue/models/api/optics/LensletGeometry.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def BeamSplitterApi {
            doc /* Raw C++ Api::Optics::BeamSplitter; src/glue/models/api/optics/BeamSplitter.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def ScreenMotionApi {
            doc /* Raw C++ Api::Optics::ScreenMotion; src/glue/models/api/optics/ScreenMotion.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def WavefrontSensorApi {
            doc /* Raw C++ Api::Optics::WavefrontSensor; src/glue/models/api/optics/WavefrontSensor.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def PhaseReconstructorApi {
            doc /* Raw C++ Api::Optics::PhaseReconstructor; src/glue/models/api/optics/PhaseReconstructor.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def WavefrontBasisApi {
            doc /* Raw C++ Api::Optics::WavefrontBasis; src/glue/models/api/optics/WavefrontBasis.hpp. No native instance is constructed for this API contract. */
            action PointGradient {
                doc /* Native std::array<double,2> PointGradient(std::size_t mode,double x_m,double y_m) const. Analytic point derivative in inverse meters, not an area-averaged WFS slope. Unsupported basis families throw explicitly. */
                in attribute mode : Integer;
                in attribute x_m : Real;
                in attribute y_m : Real;
                out attribute result : Real[2] ordered;
            }
            action BoundsOnDisk {
                doc /* Native std::array<double,3> BoundsOnDisk(std::size_t mode,double radius_m) const. Conservative absolute bounds of value, dx and dy on the physical disk. Applied mirror coefficients remain owned by MirrorSurface. */
                in attribute mode : Integer;
                in attribute radius_m : Real;
                out attribute result : Real[3] ordered;
            }
        }
        abstract part def MirrorCommandSourceApi {
            doc /* Raw C++ Api::Optics::MirrorCommandSource; src/glue/models/api/optics/MirrorControl.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def CommandMapperApi {
            doc /* Raw C++ Api::Optics::CommandMapper; src/glue/models/api/optics/MirrorControl.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def MirrorSurfaceApi {
            doc /* Raw C++ Api::Optics::MirrorSurface; src/glue/models/api/optics/MirrorControl.hpp. No native instance is constructed for this API contract. */
        }
        abstract part def PowerMeterApi {
            doc /* Raw C++ Api::Optics::PowerMeter; src/glue/models/api/optics/PowerMeter.hpp. No native instance is constructed for this API contract. */
        }
        item def LensSettingsFrame {
            doc /* Native API/value: src/glue/models/api/optics/LensSettings.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            attribute generation : Integer {
                doc /* Monotonic physical-prescription generation. */
            }
            attribute time_s : Real {
                doc /* Publication time, s. */
            }
            attribute changeTime_s : Real {
                doc /* Actual model tick when applied prescription changed, s; -1 before first change. */
            }
            attribute focalLength_m : Real {
                doc /* Signed ideal focal length, m; positive converges. */
            }
            attribute clearAperture_m : Real {
                doc /* Circular clear-aperture diameter, m; zero disables clipping. */
            }
            attribute centerX_m : Real {
                doc /* Lens offset from optical-grid origin, m. */
            }
            attribute centerY_m : Real {
                doc /* Lens offset from optical-grid origin, m. */
            }
            attribute identity : String {
                doc /* Canonical physical prescription, independent of publication time. */
            }
        }
        item def OpticalCalibrationFrame {
            doc /* Native API/value: src/glue/models/api/optics/OpticalCalibration.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            attribute time_s : Real {
                doc /* s */
            }
            attribute generation : Integer;
            attribute valid : Boolean;
            attribute calibrationIdentity : String;
            attribute reason : String;
            attribute observedLensSettingsIdentities : String [*] ordered;
            attribute observedWavelengths_nm : Real [*] ordered {
                doc /* nm */
            }
        }
        item def SpectralCoefficients {
            doc /* Native API/value: src/glue/models/api/optics/SpectralResponse.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            item transmission : ApiValue {
                doc /* std::complex<double>; power-normalized complex transmission amplitude, including phase. */
            }
            item reflection : ApiValue {
                doc /* std::complex<double>; power-normalized complex reflection amplitude, including phase. */
            }
            action TransmissionPower {
                doc /* Native C++: double TransmissionPower() const. Non-executable interface signature; physics executes only in native Glue models. */
                out attribute result : Real;
            }
            action ReflectionPower {
                doc /* Native C++: double ReflectionPower() const. Non-executable interface signature; physics executes only in native Glue models. */
                out attribute result : Real;
            }
            action LossFraction {
                doc /* Native C++: double LossFraction() const. Non-executable interface signature; physics executes only in native Glue models. */
                out attribute result : Real;
            }
        }
        item def ThermalMaterialProperties {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMaterial.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            attribute density_kg_m3 : Real {
                doc /* Mass density, kg/m^3. */
            }
            attribute specificHeat_J_kg_K : Real {
                doc /* Specific heat, J/(kg K). */
            }
            attribute diffusivity_m2_s : Real {
                doc /* Transverse diffusivity, m^2/s. */
            }
            attribute absorption_m_inv : Real {
                doc /* Intensity absorption coefficient, 1/m; excludes scattering. */
            }
            attribute dn_dT_K_inv : Real {
                doc /* Refractive-index temperature derivative, 1/K. */
            }
            attribute heatConversionFraction : Real {
                doc /* Fraction 0..1 of absorbed optical energy deposited as local heat. */
            }
            attribute referenceTemperature_K : Real {
                doc /* Reference temperature, K; thermal state stores its change. */
            }
            action VolumetricHeatCapacity_J_m3_K {
                doc /* Native C++: double VolumetricHeatCapacity_J_m3_K() const. Non-executable interface signature; physics executes only in native Glue models. */
                out attribute result : Real;
            }
            action Validate {
                doc /* Native C++: void Validate() const. Non-executable interface signature; physics executes only in native Glue models. */
            }
        }
        item def ThermalDomainSpec {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            attribute frameIdentity : String {
                doc /* Physical domain coordinate identity; never recentered on a beam. */
            }
            attribute revision : Integer;
            item samplingGrid : ApiValue {
                doc /* Api::Optics::GridSpec; transverse sampling in the declared physical medium frame. */
            }
            attribute layerThickness_m : Real [*] ordered {
                doc /* Positive physical layer thicknesses, m. */
            }
        }
        item def ThermalStatePayload {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            doc /* Opaque immutable native temperature-state payload. Future tiled/3-D medium implementations can replace aligned layers without imposing a dense global array on optical components. */
        }
        item def ThermalSourcePayload {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            doc /* Opaque native heat-source storage; CPU/CUDA context is owned by its thermal medium. */
        }
        item def ThermalFrame {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            ref item domain : ThermalDomainSpec;
            ref item nativeState : ThermalStatePayload;
            attribute time_s : Real {
                doc /* s */
            }
            attribute generation : Integer;
            attribute sourceGeneration : Integer;
            attribute energy_J : Real {
                doc /* J; integrated energy accounting from actual discrete source/boundary fluxes. */
            }
            attribute sourceEnergy_J : Real {
                doc /* J; integrated energy accounting from actual discrete source/boundary fluxes. */
            }
            attribute boundaryEnergy_J : Real {
                doc /* J; integrated energy accounting from actual discrete source/boundary fluxes. */
            }
            attribute energyResidual_J : Real {
                doc /* J; integrated energy accounting from actual discrete source/boundary fluxes. */
            }
            attribute minimumDeltaTemperature_K : Real {
                doc /* K above reference. */
            }
            attribute maximumDeltaTemperature_K : Real {
                doc /* K above reference. */
            }
            attribute advectionSubsteps : Integer;
        }
        item def ThermalDepositFrame {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            ref part mapping : ThermalDepositMapping [1];
            item heating_W_m3 : ApiValue {
                doc /* Native RealField2D volumetric deposition, W/m^3; no host array read implied. */
            }
            attribute beamIdentity : String;
            attribute traversalIdentity : String;
            attribute time_s : Real {
                doc /* s */
            }
            attribute generation : Integer;
            attribute fieldGeneration : Integer;
            attribute mediumGeneration : Integer;
            attribute incidentPower_W : Real {
                doc /* W; depositedHeat excludes heat deliberately omitted for passive_probe. */
            }
            attribute transmittedPower_W : Real {
                doc /* W; depositedHeat excludes heat deliberately omitted for passive_probe. */
            }
            attribute absorbedPower_W : Real {
                doc /* W; depositedHeat excludes heat deliberately omitted for passive_probe. */
            }
            attribute depositedHeat_W : Real {
                doc /* W; depositedHeat excludes heat deliberately omitted for passive_probe. */
            }
            attribute omittedProbeHeat_W : Real {
                doc /* W; depositedHeat excludes heat deliberately omitted for passive_probe. */
            }
        }
        item def ThermalSourceFrame {
            doc /* Native API/value: src/glue/models/api/optics/ThermalMedium.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            ref item domain : ThermalDomainSpec;
            ref item nativeSource : ThermalSourcePayload;
            attribute time_s : Real {
                doc /* s */
            }
            attribute depositedHeat_W : Real {
                doc /* W */
            }
            attribute omittedProbeHeat_W : Real {
                doc /* W */
            }
            attribute generation : Integer;
            attribute mediumGeneration : Integer;
            attribute contributionIdentities : String [*] ordered;
        }
        item def ThermalSliceAudit {
            doc /* Native API/value: src/glue/models/api/optics/ThermalComputeBackend.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            attribute incidentPower_W : Real {
                doc /* W */
            }
            attribute transmittedPower_W : Real {
                doc /* W */
            }
            attribute absorbedPower_W : Real {
                doc /* W */
            }
            attribute depositedHeat_W : Real {
                doc /* W */
            }
            attribute invalidSamples : Integer;
        }
        item def OpticalExposure {
            doc /* Native API/value: src/glue/models/api/optics/OpticalExposureSource.hpp. Native publication metadata; backing field/state allocations remain opaque and resident. */
            attribute sensor : String;
            attribute samplingMode : String;
            item irradiance : ApiValue {
                doc /* SampledPlane2D exposure-mean sample; consult radiometricConvention before treating values as optical watts. */
            }
            attribute generation : Integer;
            attribute exposureStart_s : Real {
                doc /* s */
            }
            attribute exposureEnd_s : Real {
                doc /* s */
            }
            attribute sampleTime_s : Real {
                doc /* s */
            }
            attribute availableTime_s : Real {
                doc /* s */
            }
            attribute wavelength_nm : Real {
                doc /* Reference wavelength, nm. */
            }
            attribute radiometricConvention : String {
                doc /* physical-irradiance for ordinary cameras; qe-normalized-photon-equivalent-irradiance for SpectralPhysicalCamera. The latter is not a watt reading. */
            }
            attribute componentWavelengths_nm : Real [*] ordered {
                doc /* Independent contributing wavelengths, nm. */
            }
            attribute componentQuantumEfficiencies : Real [*] ordered {
                doc /* Absolute QE for each wavelength, 0..1. */
            }
            attribute conversionReferenceWavelength_nm : Real {
                doc /* nm */
            }
            attribute conversionReferenceQE : Real {
                doc /* Reference detector QE used once for conversion. */
            }
        }
        item def ApiValue;
        item def OpticalField;
        item def CameraFrame;
        item def SlopeMeasurement;
        item def WavefrontEstimate;
        item def CommandCorrectionFrame;
        item def MirrorCommandFrame;
        item def MirrorSurfaceFrame;
        item def FieldMetricReading;
        item def CalibrationPayload;
        port def FieldPort {
            out item value : OpticalField;
        }
        port def CameraPort {
            out item value : CameraFrame;
        }
        port def SlopePort {
            out item value : SlopeMeasurement;
        }
        port def EstimatePort {
            out item value : WavefrontEstimate;
        }
        port def CorrectionPort {
            out item value : CommandCorrectionFrame;
        }
        port def CommandPort {
            out item value : MirrorCommandFrame;
        }
        port def SurfacePort {
            out item value : MirrorSurfaceFrame;
        }
        port def MetricsPort {
            out item value : FieldMetricReading;
        }
        port def CalibrationPort {
            out item value : CalibrationPayload;
        }
    }
    package Optics {
        private import glueoptics::OpticsApi::*;
        abstract part def LensSettings :> LensSettingsSource, GlueCore::OrderObject {
            doc /* Native class Optics::LensSettings; src/glue/models/optics/LensSettings.hpp. Common native implementation base without a factory generator, owning timed immutable shared prescriptions. Multiple field applications reference one physical provider. Inherits raw LensSettingsSource plus Glue OrderObject; framework lifecycle is omitted. */
            attribute focalLength : Real {
                doc /* Native input a_focalLength, optional; Glue DISTANCE converted to m. Nonzero signed ideal optical power; positive converges; no physical translation. */
            }
            attribute clearAperture : Real {
                doc /* Native input a_clearAperture, optional; Glue DISTANCE converted to m. Diameter; zero disables clipping. */
            }
            attribute centerX : Real {
                doc /* Native input a_centerX, optional; Glue DISTANCE converted to m. */
            }
            attribute centerY : Real {
                doc /* Native input a_centerY, optional; Glue DISTANCE converted to m. */
            }
            attribute observed_settingsGeneration : Integer {
                doc /* Registered output settingsGeneration. */
            }
            attribute observed_appliedFocalLength : Real {
                doc /* Registered output appliedFocalLength, m. */
            }
            attribute observed_settingChangeTime_s : Real {
                doc /* Registered output settingChangeTime_s, s. */
            }
            attribute observed_settingsIdentity : String {
                doc /* Registered output settingsIdentity. */
            }
        }
        part def ConstantLensSettings :> LensSettings {
            doc /* Native class Optics::ConstantLensSettings; src/glue/models/optics/LensSettings.hpp. Registered provider with fixed ideal focal length/aperture; inherits the common publication, inputs and outputs unchanged. */
        }
        part def TableDrivenLensSettings :> LensSettings {
            doc /* Native class Optics::TableDrivenLensSettings; src/glue/models/optics/LensSettings.hpp. Timed ideal focal-length commands; holds endpoint values outside table; does not simulate lens-positioning mechanics. */
            attribute timeOrigin : Real {
                doc /* Native input a_timeOrigin, optional; Glue TIME converted to s. */
            }
            attribute times : Real [*] ordered {
                doc /* Native input a_times, required; strictly increasing relative seconds, first knot zero. */
            }
            attribute focalLengths : Real [*] ordered {
                doc /* Native input a_focalLengths, required; meters per knot, held piecewise constant. Changes apply at provider ticks and publish actual change times. */
            }
        }
        part def AdjustableThinLens :> BeamPropagation {
            doc /* Native class Optics::AdjustableThinLens; src/glue/models/optics/AdjustableThinLens.hpp. Applies existing ThinLensOperator to one wavelength-bearing inputField; inherits FieldSource/BeamPropagation. Each independent field gets its own correct wavelength-dependent phase; shared prescription does not merge optical fields. */
            ref part lensSettings : LensSettingsSource [1] {
                doc /* Required native reference m_settings; shared physical prescription updated before every referencing field. */
            }
            ref part fftSolver : FftSolver [1] {
                doc /* Required native reference m_fftSolver; CPU/CUDA context. */
            }
            attribute observed_settingsGeneration : Integer {
                doc /* Registered output settingsGeneration. */
            }
            attribute observed_operatorBuilds : Integer {
                doc /* Registered output operatorBuilds; counts physical prescription changes. */
            }
            attribute observed_appliedFocalLength : Real {
                doc /* Registered output appliedFocalLength, m. */
            }
            attribute observed_settingsIdentity : String {
                doc /* Registered output settingsIdentity. */
            }
        }
        part def OpticalCalibrationGuard :> OpticalCalibrationSource, GlueCore::OrderObject {
            doc /* Native class Optics::OpticalCalibrationGuard; src/glue/models/optics/OpticalCalibrationGuard.hpp. Fail-fast compatibility guard before acquisition/control. Validates sampled lens settings and wavelengths against explicit calibration record; does not fit or establish measurement accuracy. */
            ref part lensSettings : LensSettingsSource [*] ordered {
                doc /* Optional native reference m_lensSettings; zero or more declared covered settings. */
            }
            ref part fields : FieldSourceApi [1..*] ordered {
                doc /* Required native reference m_fields; wavelength/order matches expectedWavelengths_nm. */
            }
            attribute calibrationIdentity : String {
                doc /* Required native input a_calibrationIdentity; identity from actual calibration record. */
            }
            attribute expectedLensSettingsIdentities : String [*] ordered {
                doc /* Optional input a_expectedLensSettingsIdentities, ordered with lensSettings. */
            }
            attribute expectedWavelengths_nm : Real [*] ordered {
                doc /* Required input a_expectedWavelengths_nm; positive calibrated wavelengths, nm, in fields order. */
            }
            attribute observed_valid : Boolean {
                doc /* Registered output valid. */
            }
            attribute observed_validationGeneration : Integer {
                doc /* Registered output validationGeneration. */
            }
            attribute observed_reason : String {
                doc /* Registered output reason. */
            }
        }
        part def IdealDichroicResponse :> SpectralResponse, GlueCore::Object {
            doc /* Native class Optics::IdealDichroicResponse; src/glue/models/optics/SpectralResponse.hpp. Explicit idealized passive edge response, with loss/leakage allowed; validates T>=0, R>=0, T+R<=1. Evaluate returns complex amplitudes sqrt(T/R) with prescribed phases. */
            attribute cutoffWavelength_nm : Real {
                doc /* Optional native input, nm; long-side-inclusive edge. */
            }
            attribute transitionWidth_nm : Real {
                doc /* Optional native input, nm; zero is sharp. */
            }
            attribute shortTransmission : Real {
                doc /* Optional intensity transmission, dimensionless fraction. */
            }
            attribute shortReflection : Real {
                doc /* Optional intensity reflection, dimensionless fraction. */
            }
            attribute longTransmission : Real {
                doc /* Optional intensity transmission, dimensionless fraction. */
            }
            attribute longReflection : Real {
                doc /* Optional intensity reflection, dimensionless fraction. */
            }
            attribute transmissionPhase_rad : Real {
                doc /* Optional prescribed scalar phase, rad; not measured coating phase. */
            }
            attribute reflectionPhase_rad : Real {
                doc /* Optional prescribed scalar phase, rad; not measured coating phase. */
            }
        }
        part def TabulatedSpectralResponse :> SpectralResponse, GlueCore::Object {
            doc /* Native class Optics::TabulatedSpectralResponse; src/glue/models/optics/SpectralResponse.hpp. Interpolates POWER and unwrapped phase, then forms complex coefficients; never interpolates complex amplitudes or extrapolates outside table except machine-roundoff endpoint tolerance. */
            attribute wavelengths_nm : Real [*] ordered {
                doc /* Required native input; strictly increasing positive wavelengths, nm. */
            }
            attribute transmission : Real [*] ordered {
                doc /* Required intensity transmission per knot, dimensionless. */
            }
            attribute reflection : Real [*] ordered {
                doc /* Required intensity reflection per knot, dimensionless. */
            }
            attribute transmissionPhase_rad : Real [*] ordered {
                doc /* Required unwrapped phase per knot, rad; declared if unmeasured. */
            }
            attribute reflectionPhase_rad : Real [*] ordered {
                doc /* Required unwrapped phase per knot, rad; declared if unmeasured. */
            }
            attribute referenceIncidence_deg : Real {
                doc /* Optional fixed chief incidence, degrees. */
            }
            attribute maxAngleDeviation_deg : Real {
                doc /* Optional bound |chief-reference|+cone half angle, degrees; rejects unsupported incidence. */
            }
            attribute polarization : String {
                doc /* Optional declared scalar, s or p response; no polarization mixing. */
            }
        }
        part def PortSpectralResponse :> SpectralResponse, GlueCore::Object {
            doc /* Native class Optics::PortSpectralResponse; src/glue/models/optics/SpectralResponse.hpp. One scalar response per physical incident face. EvaluateAtPort selects its provider; Evaluate without a port explicitly fails. Consumer validates reciprocal connection coefficients. */
            ref part portResponses : SpectralResponse [4] ordered {
                doc /* Required ordered native m_portResponses, physical ports 0..3. Each child is a scalar coating provider, no recursive port adapters. */
            }
        }
        part def DichroicBeamSplitter :> Dichroic, GlueCore::Object {
            doc /* Native class Optics::DichroicBeamSplitter; src/glue/models/optics/Dichroic.hpp. One shared physical reciprocal splitter, not a composite optical field. Each DichroicFieldOutput selects one incoming field and one physical output. Same-wavelength coherent mixing is rejected; unfolded axes preserve grid and curvature; no hidden image inversion. */
            ref part inputFields : FieldSourceApi [1..*] ordered {
                doc /* Required ordered native m_inputs; unique wavelengths and one shared execution backend; fields remain independent. */
            }
            ref part response : SpectralResponse [1] {
                doc /* Required native m_response; passive complex wavelength/port response. */
            }
            attribute inputPorts : Integer [*] ordered {
                doc /* Required native a_inputPorts, one physical incident port 0..3 per field. */
            }
            attribute incidenceAngles_deg : Real [*] ordered {
                doc /* Optional native a_incidenceAngles_deg; one per field, degrees; defaults45. */
            }
            attribute coneHalfAngles_deg : Real [*] ordered {
                doc /* Optional native a_coneHalfAngles_deg; one per field, degrees; defaults zero. */
            }
        }
        part def DichroicFieldOutput :> FieldSource {
            doc /* Native class Optics::DichroicFieldOutput; src/glue/models/optics/Dichroic.hpp. Independent wavelength-bearing contribution at a physical output port; complex amplitude/phase applied with native backend. Retains wavelength, grid, curvature and clock/context guards; no mixed-wavelength complex field. */
            ref part splitter : Dichroic [1] {
                doc /* Required native m_splitter; same shared physical dichroic for all branch contributions. */
            }
            attribute inputIndex : Integer {
                doc /* Optional zero-based native a_inputIndex selects one input field. */
            }
            attribute outputPort : Integer {
                doc /* Optional native a_outputPort, physical port0..3; must connect to selected input via transmission/reflection. */
            }
        }
        part def SpectralPhysicalCamera :> PhysicalCamera {
            doc /* Native class Optics::SpectralPhysicalCamera; src/glue/models/optics/SpectralPhysicalCamera.hpp. Inherits existing camera exposure schedule, physical pixel sampling and DetectorCore. Sums expected photoelectrons with each wavelength/QE, then performs ONE physical readout/noise application per exposure. signalMode must be physical; no separate detector noise per wavelength. Exposure diagnostic is labeled photon-equivalent, not physical optical watts. */
            ref part additionalFields : FieldSourceApi [*] ordered {
                doc /* Optional ordered native m_additionalFields; each wavelength already propagated through its own relay/lenslet to this detector plane. Inherited propagation reference is first field. */
            }
            attribute quantumEfficiencies : Real [*] ordered {
                doc /* Optional native a_quantumEfficiencies; absolute QE0..1, inherited propagation first, then additionalFields. Empty uses detector QE for every field. */
            }
            attribute independentTimeAveragedFields : Boolean {
                doc /* Native a_independentTimeAveragedFields; explicitly true for multiple fields. Coherent interference/beating absent or averaged over exposure. */
            }
        }
        part def ConstantThermalMaterial :> ThermalMaterial, GlueCore::Object {
            doc /* Native class Optics::ConstantThermalMaterial; src/glue/models/optics/ThermalMaterial.hpp. Constant nondispersive replaceable material provider. Defaults are verification values, not calibrated atmospheric properties; positivity/passivity and validity bounds checked. */
            attribute density_kg_m3 : Real {
                doc /* Optional native input a_properties.density_kg_m3; kg/m^3. */
            }
            attribute specificHeat_J_kg_K : Real {
                doc /* Optional native input a_properties.specificHeat_J_kg_K; J/(kg K). */
            }
            attribute diffusivity_m2_s : Real {
                doc /* Optional native input a_properties.diffusivity_m2_s; m^2/s, transverse diffusion. */
            }
            attribute absorption_m_inv : Real {
                doc /* Optional native input a_properties.absorption_m_inv; 1/m, intensity absorption; scattering excluded. */
            }
            attribute dn_dT_K_inv : Real {
                doc /* Optional native input a_properties.dn_dT_K_inv; 1/K, thermo-optic refractive-index derivative. */
            }
            attribute heatConversionFraction : Real {
                doc /* Optional native input a_properties.heatConversionFraction; absorbed-to-heat fraction0..1. */
            }
            attribute referenceTemperature_K : Real {
                doc /* Optional native input a_properties.referenceTemperature_K; K, reference for delta-temperature state. */
            }
            attribute minimumWavelength_nm : Real {
                doc /* Optional native a_minimumWavelength_nm, nm; zero leaves lower bound unspecified. */
            }
            attribute maximumWavelength_nm : Real {
                doc /* Optional native a_maximumWavelength_nm, nm; zero leaves upper bound unspecified. */
            }
        }
        part def UniformThermalFlow :> PrescribedFlow, GlueCore::Object {
            doc /* Native class Optics::UniformThermalFlow; src/glue/models/optics/ThermalFlow.hpp. Uniform prescribed transverse airflow in medium frame, independent of phase-screen motion. Multiple layers may have distinct velocities. */
            attribute velocityX_m_s : Real [*] ordered {
                doc /* Optional native a_velocityX_m_s; physical airflow, m/s; one value broadcasts or one per layer. */
            }
            attribute velocityY_m_s : Real [*] ordered {
                doc /* Optional native a_velocityY_m_s; physical airflow, m/s; one value broadcasts or one per layer. */
            }
        }
        part def LayeredThermalMedium :> ThermalMedium, GlueCore::OrderObject {
            doc /* Native class Optics::LayeredThermalMedium; src/glue/models/optics/ThermalMedium.hpp. Owns independent aligned transverse temperature layers. Advances on its Glue tick using the previous sealed source: explicit advection with stability substeps and first-order implicit directional diffusion. Open-boundary physical advection does not wrap or recenter heat. Interleave optical slices with existing propagation/turbulence; no axial diffusion or full compressible-fluid solver. */
            ref part fftSolver : FftSolver [1] {
                doc /* Required native m_fftSolver; thermal and optical work share execution context. */
            }
            ref part materials : ThermalMaterial [1..*] ordered {
                doc /* Required native m_materials; one broadcasts, otherwise one per thermal layer. */
            }
            ref part 'flow' : PrescribedFlow [0..1] {
                doc /* Optional native m_flow; absent means stationary air. */
            }
            attribute gridColumns : Integer {
                doc /* Required native a_gridColumns; number of transverse cells. */
            }
            attribute gridRows : Integer {
                doc /* Required native a_gridRows; number of transverse cells. */
            }
            attribute gridColumnLength : Real {
                doc /* Required native a_gridColumnLength; thermal cell width, m (not total domain width). */
            }
            attribute gridRowLength : Real {
                doc /* Required native a_gridRowLength; thermal cell height, m. */
            }
            attribute pupilCenterColumn : Real {
                doc /* Optional native a_pupilCenterColumn; coordinate-origin column; negative selects center. */
            }
            attribute pupilCenterRow : Real {
                doc /* Optional native a_pupilCenterRow; coordinate-origin row; negative selects center. */
            }
            attribute layerThickness_m : Real [*] ordered {
                doc /* Required native a_layerThickness_m; independent positive layer thicknesses, m. */
            }
            attribute initialDeltaTemperature_K : Real {
                doc /* Optional native a_initialDeltaTemperature_K; K above material reference. */
            }
            attribute materialReferenceWavelength_nm : Real {
                doc /* Optional native a_materialReferenceWavelength_nm, nm; obtains wavelength-independent transport properties. */
            }
            attribute snapshotPoolCapacity : Integer {
                doc /* Optional native a_snapshotPoolCapacity; bounded retained immutable temperature frames. */
            }
            attribute frameIdentity : String {
                doc /* Optional native a_frameIdentity; fixed physical-domain coordinate identity. */
            }
            attribute requireHeatingFrame : Boolean {
                doc /* Optional native a_requireHeatingFrame; true requires one sealed source per tick; false allows zero-source transport verification. */
            }
            attribute leftBoundary : String {
                doc /* Optional native a_leftBoundary; ambient or insulated transverse diffusion boundary. */
            }
            attribute rightBoundary : String {
                doc /* Optional native a_rightBoundary; ambient or insulated transverse diffusion boundary. */
            }
            attribute bottomBoundary : String {
                doc /* Optional native a_bottomBoundary; ambient or insulated transverse diffusion boundary. */
            }
            attribute topBoundary : String {
                doc /* Optional native a_topBoundary; ambient or insulated transverse diffusion boundary. */
            }
        }
        part def AlignedThermalView :> ThermalView, GlueCore::Object {
            doc /* Native class Optics::AlignedThermalView; src/glue/models/optics/ThermalMedium.hpp. Exact aligned optical-grid crop into one medium layer; Configure validates equal cell size and physical origin. No interpolation or automatic beam-following state. Future moving/oblique views can replace this implementation behind the raw mapping contract. */
            ref part medium : ThermalMedium [1] {
                doc /* Required native m_medium; existing shared physical heat owner. */
            }
            attribute layer : Integer {
                doc /* Optional native a_layer, zero-based. */
            }
            attribute firstColumn : Integer {
                doc /* Optional native a_firstColumn, exact aligned crop start in thermal cells. */
            }
            attribute firstRow : Integer {
                doc /* Optional native a_firstRow, exact aligned crop start in thermal cells. */
            }
        }
        part def ThermalHeatingAccumulator :> ThermalSourceProvider, GlueCore::OrderObject {
            doc /* Native class Optics::ThermalHeatingAccumulator; src/glue/models/optics/ThermalHeatingAccumulator.hpp. End-of-coupling-tick native accumulator. Canonically sums all current deposits and publishes/seals exactly one source for the next interval; rejects stale, mismatched or duplicated contributions. Probe absorption and deliberately omitted probe heat remain audited. */
            ref part medium : ThermalMedium [1] {
                doc /* Required native m_medium; seals source for this heat owner only. */
            }
            ref part sources : ThermalDepositSource [1..*] ordered {
                doc /* Required ordered native m_sources; every current physical heating/probe traversal. Physical beam/traversal identities prevent duplicate heating aliases. */
            }
            attribute snapshotPoolCapacity : Integer {
                doc /* Optional native a_snapshotPoolCapacity; bounded retained source-frame payloads. */
            }
        }
        part def AbsorbingThermalSlice :> FieldSource, ThermalDepositSource {
            doc /* Native class Optics::AbsorbingThermalSlice; src/glue/models/optics/AbsorbingThermalSlice.hpp. Reads current temperature and applies Beer-Lambert field attenuation plus wavelength-correct thermo-optic phase. Publishes native heat deposition/energy audit without advancing temperature. Existing Fresnel propagation/turbulence may be placed before/after each slice; shared state remains independent of optical traversal count. */
            ref part inputField : FieldSourceApi [1] {
                doc /* Required native m_input; existing independently propagated wavelength-bearing field. */
            }
            ref part thermalView : ThermalView [1] {
                doc /* Required native m_view; maps this traversal to shared physical medium. */
            }
            attribute beamIdentity : String {
                doc /* Required native a_beamIdentity; physical beam identity, shared by aliases. */
            }
            attribute traversalIdentity : String {
                doc /* Required native a_traversalIdentity; unique physical passage; prevents alias double-heating. */
            }
            attribute heatingRole : String {
                doc /* Optional native a_heatingRole: active_heater or passive_probe. Both absorb light; omitted probe heat is reported. */
            }
            attribute depositSnapshotPoolCapacity : Integer {
                doc /* Optional native a_depositSnapshotPoolCapacity; bounded immutable deposition snapshots. */
            }
        }
        part def ThermalFrameWriter :> GlueCore::OrderObject {
            doc /* Native class Optics::ThermalFrameWriter; src/glue/models/optics/ThermalFrameWriter.hpp. Diagnostic writer, not a physical heat owner. Copies only requested scalar audits normally; full temperature downloads occur only when explicitly requested. */
            ref part medium : ThermalMedium [1] {
                doc /* Required native m_medium; heat state and compact native energy summary. */
            }
            ref part depositions : ThermalDepositSource [*] ordered {
                doc /* Optional native m_sources; current traversal energy audits. */
            }
            attribute filename : String {
                doc /* Required native a_filename; compact temperature/energy CSV. */
            }
            attribute temperatureFilename : String {
                doc /* Optional native a_temperatureFilename; explicit float32 snapshots with CSV metadata. Empty keeps arrays resident. */
            }
            attribute depositionFilename : String {
                doc /* Optional native a_depositionFilename; defaults filename.deposition.csv when deposition refs exist. */
            }
        }
        part def StaticFieldSource :> PinnedNominalFieldSource {
            doc /* Native class Optics::StaticFieldSource; src/glue/models/optics/StaticFieldSource.hpp. Continuously emitting fixed complex field. Inherits filename, plane metadata and fftSolver reference from PinnedNominalFieldSource, loading once into native storage. Publishes unchanged samples at current simulation time; no propagation or repeated disk read. */
        }
        part def FieldWindow :> BeamPropagation {
            doc /* Native class Optics::FieldWindow; src/glue/models/optics/FieldWindow.hpp. Exact rectangular same-plane crop with native CPU/CUDA storage. Preserves pitch, physical sample coordinates and retained complex amplitudes; does not recenter, interpolate or renormalize. */
            attribute firstColumn : Integer {
                doc /* Optional native a_firstColumn; zero-based crop start, no wrapping. */
            }
            attribute firstRow : Integer {
                doc /* Optional native a_firstRow; zero-based crop start, no wrapping. */
            }
            attribute outputColumns : Integer {
                doc /* Required native a_outputColumns; positive retained count within input grid. */
            }
            attribute outputRows : Integer {
                doc /* Required native a_outputRows; positive retained count within input grid. */
            }
        }
        part def FourierGridRefinement :> BeamPropagation {
            doc /* Native class Optics::FourierGridRefinement; src/glue/models/optics/FourierGridRefinement.hpp. Native same-plane Fourier refinement, not an additional physical propagation distance; preserves physical extent while refining sampled pitch. Uses existing inputField execution context. */
            attribute outputColumns : Integer {
                doc /* Required native a_outputColumns, at least input column count; physical width unchanged. */
            }
            attribute outputRows : Integer {
                doc /* Required native a_outputRows, at least input row count; physical height unchanged. */
            }
        }
        part def OpticalAttenuator :> BeamPropagation {
            doc /* Native class Optics::OpticalAttenuator; src/glue/models/optics/OpticalAttenuator.hpp. Passive scalar optical attenuation of one wavelength-bearing field without grid changes or additional propagation; inputField inherited from BeamPropagation. */
            ref part fftSolver : FftSolver [1] {
                doc /* Required native m_fftSolver; chosen CPU/CUDA execution context. */
            }
            attribute transmission : Real {
                doc /* Optional native a_transmission; passive intensity fraction0..1; field amplitude multiplied by sqrt(transmission). */
            }
        }
        part def TabulatedInfluenceBasis :> WavefrontBasis {
            doc /* Native class Optics::TabulatedInfluenceBasis; src/glue/models/optics/TabulatedInfluenceBasis.hpp. Measured or independently generated mirror influence maps with declared spatial coordinates/gains. Bilinear spatial interpolation is evaluated when optical modes are built; maps are never renormalized; content fingerprint identifies calibration applicability. */
            attribute actuatorIds : String [*] ordered {
                doc /* Required native a_actuatorIds; unique stable IDs defining map/command order. */
            }
            attribute actuatorX_m : Real [*] ordered {
                doc /* Required native a_actuatorX_m; physical actuator locations, m. */
            }
            attribute actuatorY_m : Real [*] ordered {
                doc /* Required native a_actuatorY_m; physical actuator locations, m. */
            }
            attribute sampleX_m : Real [*] ordered {
                doc /* Required native a_x_m; strictly increasing physical sample coordinates, m. */
            }
            attribute sampleY_m : Real [*] ordered {
                doc /* Required native a_y_m; strictly increasing physical sample coordinates, m. */
            }
            attribute surfaceGains : Real [*] ordered {
                doc /* Required native a_values; dimensionless surface displacement per meter command, actuator-major then row-major[y,x]. Measured gains and coupling preserved. */
            }
            attribute outsideDomain : String {
                doc /* Optional native a_outsideDomain: error rejects outside measured domain; zero explicitly truncates. */
            }
            doc /* Implements inherited native WavefrontBasis methods: std::string Identity() const; std::size_t Size() const; double Value(std::size_t mode,double x_m,double y_m) const; std::array<double,2> AverageGradient(std::size_t mode,double x_m,double y_m,double widthX_m,double widthY_m) const. Mode indices are zero-based; coordinates and averaging widths are meters. */
        }
        part def FieldWriter :> GlueCore::OrderObject {
            doc /* Native class Optics::FieldWriter; src/glue/models/optics/FieldWriter.hpp. Synchronous diagnostic observer, once per field generation. Its Glue rate controls explicit field readback cadence; retains only current frame, without unbounded queues or optical evolution. */
            ref part propagation : FieldSourceApi [1] {
                doc /* Required native m_propagation; published optical plane to observe. */
            }
            attribute filename : String {
                doc /* Required native a_filename; plane output file with metadata CSV. */
            }
            attribute quantity : String {
                doc /* Optional native a_quantity: phase, amplitude or irradiance. */
            }
            attribute observed_framesWritten : Integer {
                doc /* Registered output framesWritten. */
            }
        }
        part def CameraFrameWriter :> GlueCore::OrderObject {
            doc /* Native class Optics::CameraFrameWriter; src/glue/models/optics/CameraFrameWriter.hpp. Writes detector codes once per camera generation. No optical propagation, photon conversion or additional detector-noise generation. */
            ref part camera : CameraModelApi [1] {
                doc /* Required native m_camera; quantized detector output provider. */
            }
            attribute filename : String {
                doc /* Required native a_filename; little-endian uint16 codes with JSON geometry and CSV exposure metadata, ADC depth1..16. */
            }
            attribute observed_framesWritten : Integer {
                doc /* Registered output framesWritten. */
            }
        }
        part def WavefrontFrameWriter :> GlueCore::OrderObject {
            doc /* Native class Optics::WavefrontFrameWriter; src/glue/models/optics/WavefrontFrameWriter.hpp. Diagnostics for native measured slopes and reconstructed wavefront publications, preserving exposure/availability/calibration metadata. Neither optional reference is auto-satisfied; does not reconstruct or control a mirror. */
            ref part sensor : SlopeSensor [0..1] {
                doc /* Optional native m_sensor; explicitly wire if slope diagnostics needed. */
            }
            ref part reconstructor : PhaseReconstructorApi [0..1] {
                doc /* Optional native m_reconstructor; explicitly wire if estimate diagnostics needed. At least one source required. */
            }
            attribute prefix : String {
                doc /* Optional native a_prefix; output filename prefix for slopes/estimates CSVs. */
            }
            attribute recordSlopes : Boolean [0..1] {
                doc /* Native input recordSlopes; Record per-subaperture slopes when a sensor is wired; false ignores even an auto-satisfied sensor. (Optional). Native type bool. */
            }
        }
        part def MirrorSurfaceWriter :> GlueCore::OrderObject {
            doc /* Native class Optics::MirrorSurfaceWriter; src/glue/models/optics/MirrorSurfaceWriter.hpp. Diagnostic observer once per mirror surface generation; no command application or surface dynamics. */
            ref part surface : MirrorSurfaceApi [1] {
                doc /* Required native m_surface; actual applied physical mirror surface. */
            }
            attribute filename : String {
                doc /* Required native a_filename; CSV surface/command timing, coefficients in m and limitedFraction. */
            }
        }
        abstract part def FieldSource :> FieldSourceApi, GlueCore::OrderObject {
            doc /* Native type Optics::FieldSource; src/glue/models/optics/FieldSource.hpp:11. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute planeName : String {
                doc /* Native input planeName -> a_planeName (std::string). Exact registration/description and unit family: RegisterInput(&a_planeName,InputOptions("planeName").Description("Published optical plane identifier.").Optional()) */
            }
            attribute snapshotPoolCapacity : Integer {
                doc /* Native input snapshotPoolCapacity -> a_snapshotPoolCapacity (std::size_t). Exact registration/description and unit family: RegisterInput(&a_snapshotPoolCapacity,InputOptions("snapshotPoolCapacity").Description( "Maximum retained native snapshots; release readers before reusing storage.").Optional()) */
            }
            port fieldOut : FieldPort;
            action GetGrid {
                doc /* Native C++ signature: virtual GridSpec GetGrid() const = 0; source src/glue/models/api/optics/FieldSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetWavelength_nm {
                doc /* Native C++ signature: virtual double GetWavelength_nm() const = 0; source src/glue/models/api/optics/FieldSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetComputeBackend {
                doc /* Native C++ signature: virtual std::shared_ptr<ComputeBackend> GetComputeBackend() const = 0; source src/glue/models/api/optics/FieldSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetFieldFrame {
                doc /* Native C++ signature: virtual std::shared_ptr<const FieldFrame> GetFieldFrame() const = 0; source src/glue/models/api/optics/FieldSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def LaserSource :> LaserSourceApi, FieldSource {
            doc /* Native type Optics::LaserSource; src/glue/models/optics/LaserSource.hpp:28. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute gridColumns : Integer {
                doc /* Native input gridColumns -> a_gridColumns (std::size_t). Exact registration/description and unit family: RegisterInput( &a_gridColumns , InputOptions( "gridColumns" , "Grid Columns" , "Number of columns on grid" , true ) ) */
            }
            attribute gridRows : Integer {
                doc /* Native input gridRows -> a_gridRows (std::size_t). Exact registration/description and unit family: RegisterInput( &a_gridRows , InputOptions( "gridRows" , "Grid Rows" , "Number of rows on grid" , true ) ) */
            }
            attribute gridColumnLength : Real {
                doc /* Native input gridColumnLength -> a_gridColumnLength (double). Exact registration/description and unit family: RegisterInput( &a_gridColumnLength , InputOptions( "gridColumnLength" , "Grid Column Length" , "Length of each grid column" , true , glue::Units::DISTANCE() ) ) */
            }
            attribute gridRowLength : Real {
                doc /* Native input gridRowLength -> a_gridRowLength (double). Exact registration/description and unit family: RegisterInput( &a_gridRowLength , InputOptions( "gridRowLength" , "Grid Row Length" , "Length of each grid row" , true , glue::Units::DISTANCE() ) ) */
            }
            attribute pupilDiameter : Real {
                doc /* Native input pupilDiameter -> a_pupilDiameter (double). Exact registration/description and unit family: RegisterInput( &a_pupilDiameter , InputOptions( "pupilDiameter" , "Pupil Diameter" , "Active pupil diameter" , false , glue::Units::DISTANCE() ) ) */
            }
            attribute pupilCenterColumn : Real {
                doc /* Native input pupilCenterColumn -> a_pupilCenterColumn (double). Exact registration/description and unit family: RegisterInput( &a_pupilCenterColumn , InputOptions( "pupilCenterColumn" , "Pupil Center Column" , "Column on grid where pupil center is located" , false ) ) */
            }
            attribute pupilCenterRow : Real {
                doc /* Native input pupilCenterRow -> a_pupilCenterRow (double). Exact registration/description and unit family: RegisterInput( &a_pupilCenterRow , InputOptions( "pupilCenterRow" , "Pupil Center Row" , "Row on grid where pupil center is located" , false ) ) */
            }
            attribute wavelength : Real {
                doc /* Native input wavelength -> a_wavelength_nm (double). Exact registration/description and unit family: RegisterInput( &a_wavelength_nm , InputOptions( "wavelength" , "Wavelength" , "Laser wavelength." , true , glue::Units::DISTANCE(), "nm", "nm" ) ) */
            }
            attribute waistRadius : Real {
                doc /* Native input waistRadius -> a_waistRadius (double). Exact registration/description and unit family: RegisterInput( &a_waistRadius , InputOptions( "waistRadius" , "Waist Radius" , "1/e field radius (Gaussian) or top-hat radius (FlatTop)." , true , glue::Units::DISTANCE() ) ) */
            }
            attribute initPower : Real {
                doc /* Native input initPower -> a_initPower (double). Exact registration/description and unit family: RegisterInput( &a_initPower , InputOptions( "initPower" , "Initial Beam Power" , "Initial Beam Power" , true , glue::Units::ELECTRIC_POWER() ) ) */
            }
            attribute tip : Real {
                doc /* Native input tip -> a_initTip (double). Exact registration/description and unit family: RegisterInput( &a_initTip , InputOptions( "tip" , "Tip" , "Pointing about +y (x-slope)" , false , glue::Units::ANGLE() ) ) */
            }
            attribute tilt : Real {
                doc /* Native input tilt -> a_initTilt (double). Exact registration/description and unit family: RegisterInput( &a_initTilt , InputOptions( "tilt" , "Tilt" , "Pointing about +x (y-slope)" , false , glue::Units::ANGLE() ) ) */
            }
            attribute globalPhase : Real {
                doc /* Native input globalPhase -> a_initGlobalPhase (double). Exact registration/description and unit family: RegisterInput( &a_initGlobalPhase , InputOptions( "globalPhase" , "Global Phase" , "Global phase offset" , false , glue::Units::ANGLE() ) ) */
            }
            attribute observed_power : Real;
            ref part fftSolver : FftSolver [1];
            action GetPower {
                doc /* Native C++ signature: virtual double GetPower() const; source src/glue/models/api/optics/LaserSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetWaistRadius {
                doc /* Native C++ signature: virtual double GetWaistRadius() const; source src/glue/models/api/optics/LaserSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetTip {
                doc /* Native C++ signature: virtual double GetTip() const; source src/glue/models/api/optics/LaserSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetTilt {
                doc /* Native C++ signature: virtual double GetTilt() const; source src/glue/models/api/optics/LaserSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetGlobalPhase {
                doc /* Native C++ signature: virtual double GetGlobalPhase() const; source src/glue/models/api/optics/LaserSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action SynthesizeField {
                doc /* Native C++ signature: virtual void SynthesizeField( ComplexField2D& phasorField ) const = 0; source src/glue/models/api/optics/LaserSource.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
        }
        part def GaussianLaserSource :> LaserSource {
            doc /* Native type Optics::GaussianLaserSource; src/glue/models/optics/GaussianLaserSource.hpp:19. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute profileOrder : Real {
                doc /* Native input profileOrder -> a_profileOrder (double). Exact registration/description and unit family: RegisterInput( &a_profileOrder , InputOptions( "profileOrder" , "Super-Gaussian Order" , "1.0 = TEM00 Gaussian; >1.0 concentrates energy into a tighter core." , false ) ) */
            }
            attribute coreMix : Real {
                doc /* Native input coreMix -> a_coreMix (double). Exact registration/description and unit family: RegisterInput( &a_coreMix , InputOptions( "coreMix" , "Core Mix Fraction" , "0 = pure base profile; 0–1 blends in a narrower hot-spot core." , false ) ) */
            }
            attribute coreRadiusScale : Real {
                doc /* Native input coreRadiusScale -> a_coreRadiusScale (double). Exact registration/description and unit family: RegisterInput( &a_coreRadiusScale , InputOptions( "coreRadiusScale" , "Core Radius Scale" , "Radius of the inner hot-spot as a fraction of waist (w0)." , false ) ) */
            }
            attribute truncationRadius : Real {
                doc /* Native input truncationRadius -> a_truncationRadius (double). Exact registration/description and unit family: RegisterInput( &a_truncationRadius , InputOptions( "truncationRadius" , "Truncation Radius [x w0]" , "Radial truncation radius in units of waist; very large disables." , false ) ) */
            }
            attribute truncationEdgeFrac : Real {
                doc /* Native input truncationEdgeFrac -> a_truncationEdgeFrac (double). Exact registration/description and unit family: RegisterInput( &a_truncationEdgeFrac , InputOptions( "truncationEdgeFrac" , "Truncation Edge Width [x w0]" , "Soft-edge width for truncation in units of waist." , false ) ) */
            }
        }
        part def BeamPropagation :> BeamPropagationApi, FieldSource {
            doc /* Native type Optics::BeamPropagation; src/glue/models/optics/BeamPropagation.hpp:26. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute writeInitialIrradiance : Boolean {
                doc /* Native input writeInitialIrradiance -> a_writeInitialIrradiance (bool). Exact registration/description and unit family: RegisterInput( &a_writeInitialIrradiance , InputOptions( "writeInitialIrradiance" , "Write Initial Irradiance" , "If true, write per-frame initial irradiance snapshots to a binary file." , false ) ) */
            }
            attribute initialIrradianceFilename : String {
                doc /* Native input initialIrradianceFilename -> a_initialIrradianceFilename (std::string). Exact registration/description and unit family: RegisterInput( &a_initialIrradianceFilename , InputOptions( "initialIrradianceFilename" , "Initial Irradiance Filename" , "Relative filename for initial irradiance dumps (appended as frames)." , false ) ) */
            }
            attribute writeFinalIrradiance : Boolean {
                doc /* Native input writeFinalIrradiance -> a_writeFinalIrradiance (bool). Exact registration/description and unit family: RegisterInput( &a_writeFinalIrradiance , InputOptions( "writeFinalIrradiance" , "Write Final Irradiance" , "If true, write per-frame final irradiance snapshots to a binary file." , false ) ) */
            }
            attribute finalIrradianceFilename : String {
                doc /* Native input finalIrradianceFilename -> a_finalIrradianceFilename (std::string). Exact registration/description and unit family: RegisterInput( &a_finalIrradianceFilename , InputOptions( "finalIrradianceFilename" , "Final Irradiance Filename" , "Relative filename for final irradiance dumps (appended as frames)." , false ) ) */
            }
            attribute writeInitialAmplitude : Boolean {
                doc /* Native input writeInitialAmplitude -> a_writeInitialAmplitude (bool). Exact registration/description and unit family: RegisterInput( &a_writeInitialAmplitude , InputOptions( "writeInitialAmplitude" , "Write Initial Amplitude" , "If true, write per-frame initial amplitude snapshots to a binary file." , false ) ) */
            }
            attribute initialAmplitudeFilename : String {
                doc /* Native input initialAmplitudeFilename -> a_initialAmplitudeFilename (std::string). Exact registration/description and unit family: RegisterInput( &a_initialAmplitudeFilename , InputOptions( "initialAmplitudeFilename" , "Initial Amplitude Filename" , "Relative filename for initial amplitude dumps (appended as frames)." , false ) ) */
            }
            attribute writeFinalAmplitude : Boolean {
                doc /* Native input writeFinalAmplitude -> a_writeFinalAmplitude (bool). Exact registration/description and unit family: RegisterInput( &a_writeFinalAmplitude , InputOptions( "writeFinalAmplitude" , "Write Final Amplitude" , "If true, write per-frame final amplitude snapshots to a binary file." , false ) ) */
            }
            attribute finalAmplitudeFilename : String {
                doc /* Native input finalAmplitudeFilename -> a_finalAmplitudeFilename (std::string). Exact registration/description and unit family: RegisterInput( &a_finalAmplitudeFilename , InputOptions( "finalAmplitudeFilename" , "Final Amplitude Filename" , "Relative filename for final amplitude dumps (appended as frames)." , false ) ) */
            }
            attribute writeInitialPhase : Boolean {
                doc /* Native input writeInitialPhase -> a_writeInitialPhase (bool). Exact registration/description and unit family: RegisterInput( &a_writeInitialPhase , InputOptions( "writeInitialPhase" , "Write Initial Phase" , "If true, write per-frame initial phase snapshots to a binary file." , false ) ) */
            }
            attribute initialPhaseFilename : String {
                doc /* Native input initialPhaseFilename -> a_initialPhaseFilename (std::string). Exact registration/description and unit family: RegisterInput( &a_initialPhaseFilename , InputOptions( "initialPhaseFilename" , "Initial Phase Filename" , "Relative filename for initial phase dumps (appended as frames)." , false ) ) */
            }
            attribute writeFinalPhase : Boolean {
                doc /* Native input writeFinalPhase -> a_writeFinalPhase (bool). Exact registration/description and unit family: RegisterInput( &a_writeFinalPhase , InputOptions( "writeFinalPhase" , "Write Final Phase" , "If true, write per-frame final phase snapshots to a binary file." , false ) ) */
            }
            attribute finalPhaseFilename : String {
                doc /* Native input finalPhaseFilename -> a_finalPhaseFilename (std::string). Exact registration/description and unit family: RegisterInput( &a_finalPhaseFilename , InputOptions( "finalPhaseFilename" , "Final Phase Filename" , "Relative filename for final phase dumps (appended as frames)." , false ) ) */
            }
            attribute observed_powerIn : Real;
            attribute observed_powerOut : Real;
            attribute observed_energyThroughput : Real;
            attribute observed_nanCount : Integer;
            attribute observed_infCount : Integer;
            ref part inputField : FieldSourceApi [1];
            port fieldIn : ~FieldPort;
            action GetFieldPhasor {
                doc /* Native C++ signature: virtual ComplexField2D GetFieldPhasor() const; source src/glue/models/api/optics/BeamPropagation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetIrradiancePlane {
                doc /* Native C++ signature: virtual SampledPlane2D GetIrradiancePlane() const; source src/glue/models/api/optics/BeamPropagation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetAmplitudePlane {
                doc /* Native C++ signature: virtual SampledPlane2D GetAmplitudePlane() const; source src/glue/models/api/optics/BeamPropagation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetPhasePlane {
                doc /* Native C++ signature: virtual SampledPlane2D GetPhasePlane() const; source src/glue/models/api/optics/BeamPropagation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetPlaneDz {
                doc /* Native C++ signature: virtual double GetPlaneDz() const; source src/glue/models/api/optics/BeamPropagation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetBandlimit {
                doc /* Native C++ signature: virtual double GetBandlimit() const; source src/glue/models/api/optics/BeamPropagation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetPadFactor {
                doc /* Native C++ signature: virtual std::size_t GetPadFactor() const; source src/glue/models/api/optics/BeamPropagation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Integer;
            }
        }
        abstract part def FresnelPropagation :> BeamPropagation {
            doc /* Native type Optics::FresnelPropagation; src/glue/models/optics/FresnelPropagation.hpp:10. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute dz : Real {
                doc /* Native input dz -> a_dz (double). Exact registration/description and unit family: RegisterInput(&a_dz, InputOptions("dz", "Propagation distance", "Total path length, including distances between phase screens.", false, glue::Units::DISTANCE())) */
            }
            ref part fftSolver : FftSolver [1];
            ref part phasePerturbations : PhasePerturbation [0..*] ordered;
            action MakeStep {
                doc /* Native C++ signature: virtual std::unique_ptr<FresnelStep> MakeStep( const Api::Optics::GridSpec& input, double distance_m, bool final); source src/glue/models/optics/FresnelPropagation.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
        }
        part def FresnelFFTPropagation :> FresnelPropagation {
            doc /* Native type Optics::FresnelFFTPropagation; src/glue/models/optics/FresnelFFTPropagation.hpp:8. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute bandlimit : Real {
                doc /* Native input bandlimit -> a_bandlimit (double). Exact registration/description and unit family: RegisterInput(&a_bandlimit, InputOptions("bandlimit").Description("Radial spectral cutoff fraction in (0,1].").Optional()) */
            }
            attribute padFactor : Integer {
                doc /* Native input padFactor -> a_padFactor (std::size_t). Exact registration/description and unit family: RegisterInput(&a_padFactor, InputOptions("padFactor").Description("FFT zero-padding factor for every propagation segment; each result is cropped to the declared field domain.").Optional()) */
            }
            attribute observed_padNumColumns : Integer;
            attribute observed_padNumRows : Integer;
            attribute observed_fxScale : Real;
            attribute observed_fyScale : Real;
            attribute observed_bandlimitCutApplied : Boolean;
            attribute observed_bandlimitRadiusMax_cpm : Real;
        }
        part def ScaledFresnelPropagation :> FresnelPropagation {
            doc /* Native type Optics::ScaledFresnelPropagation; src/glue/models/optics/ScaledFresnelPropagation.hpp:8. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
        }
        part def ThinLens :> BeamPropagation {
            doc /* Native type Optics::ThinLens; src/glue/models/optics/ThinLens.hpp:14. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute focalLength : Real {
                doc /* Native input focalLength -> a_focalLength (double). Exact registration/description and unit family: RegisterInput(&a_focalLength, InputOptions("focalLength", "Focal length", "Signed paraxial focal length; positive converges, negative diverges.", false, glue::Units::DISTANCE())) */
            }
            attribute clearAperture : Real {
                doc /* Native input clearAperture -> a_clearAperture (double). Exact registration/description and unit family: RegisterInput(&a_clearAperture, InputOptions("clearAperture", "Clear aperture", "Circular clear-aperture diameter; zero disables aperture clipping.", false, glue::Units::DISTANCE())) */
            }
            attribute centerX : Real {
                doc /* Native input centerX -> a_centerX (double). Exact registration/description and unit family: RegisterInput(&a_centerX, InputOptions("centerX", "Lens center x", "Lens-center offset from the grid origin in the column direction.", false, glue::Units::DISTANCE())) */
            }
            attribute centerY : Real {
                doc /* Native input centerY -> a_centerY (double). Exact registration/description and unit family: RegisterInput(&a_centerY, InputOptions("centerY", "Lens center y", "Lens-center offset from the grid origin in the row direction.", false, glue::Units::DISTANCE())) */
            }
            ref part fftSolver : FftSolver [1];
        }
        part def BeamSplitter :> BeamSplitterApi, GlueCore::Object {
            doc /* Native type Optics::BeamSplitter; src/glue/models/optics/BeamSplitter.hpp:10. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute transmission : Real {
                doc /* Native input transmission -> a_transmission (double). Exact registration/description and unit family: RegisterInput(&a_transmission,InputOptions("transmission").Optional()) */
            }
            attribute reflection : Real {
                doc /* Native input reflection -> a_reflection (double). Exact registration/description and unit family: RegisterInput(&a_reflection,InputOptions("reflection").Optional()) */
            }
            ref part inputField : FieldSourceApi [1];
            port fieldIn : ~FieldPort;
            port transmittedFieldOut : FieldPort;
            port reflectedFieldOut : FieldPort;
            action GetInput {
                doc /* Native C++ signature: virtual std::shared_ptr<FieldSource> GetInput() const = 0; source src/glue/models/api/optics/BeamSplitter.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action Transmission {
                doc /* Native C++ signature: virtual double Transmission() const = 0; source src/glue/models/api/optics/BeamSplitter.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action Reflection {
                doc /* Native C++ signature: virtual double Reflection() const = 0; source src/glue/models/api/optics/BeamSplitter.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
        }
        part def BeamSplitterOutput :> FieldSource {
            doc /* Native type Optics::BeamSplitterOutput; src/glue/models/optics/BeamSplitter.hpp:23. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute 'port' : String {
                doc /* Native input port -> a_port (std::string). Exact registration/description and unit family: RegisterInput(&a_port,InputOptions("port").Description("transmitted or reflected, in unfolded coordinates.").Optional()) */
            }
            ref part splitter : BeamSplitterApi [1];
            port splitterFieldIn : ~FieldPort;
        }
        part def PhaseScreen :> PhasePerturbation, PhaseRealization, GlueCore::OrderObject {
            doc /* Native type Optics::PhaseScreen; src/glue/models/optics/PhaseScreen.hpp:14. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute domainColumns : Integer {
                doc /* Native input domainColumns -> a_domainColumns (std::size_t). Exact registration/description and unit family: RegisterInput(&a_domainColumns, InputOptions("domainColumns").Description("Fixed realization width; all domain inputs zero preserves legacy reader-configured sampling.").Optional()) */
            }
            attribute domainRows : Integer {
                doc /* Native input domainRows -> a_domainRows (std::size_t). Exact registration/description and unit family: RegisterInput(&a_domainRows, InputOptions("domainRows").Optional()) */
            }
            attribute domainColumnLength_m : Real {
                doc /* Native input domainColumnLength_m -> a_domainColumnLength_m (double). Exact registration/description and unit family: RegisterInput(&a_domainColumnLength_m, InputOptions("domainColumnLength_m").Description("Fixed realization column spacing in metres.").Optional()) */
            }
            attribute domainRowLength_m : Real {
                doc /* Native input domainRowLength_m -> a_domainRowLength_m (double). Exact registration/description and unit family: RegisterInput(&a_domainRowLength_m, InputOptions("domainRowLength_m").Description("Fixed realization row spacing in metres.").Optional()) */
            }
            attribute phaseCoordinateOrigin : String {
                doc /* Native input phaseCoordinateOrigin -> a_phaseCoordinateOrigin (std::string). Exact registration/description and unit family: RegisterInput(&a_phaseCoordinateOrigin, InputOptions("phaseCoordinateOrigin") .Description("Physical zero of the realization: array (legacy) or center (middle of the sampled domain). Center requires matching grid registration.").Optional()) */
            }
            attribute r0 : Real {
                doc /* Native input r0 -> a_r0 (double). Exact registration/description and unit family: RegisterInput( &a_r0 , InputOptions( "r0" , "Fried Parameter r0" , "Fried parameter at the reference wavelength." , false , glue::Units::DISTANCE() ) ) */
            }
            attribute referenceWavelength : Real {
                doc /* Native input referenceWavelength -> a_referenceWavelength_nm (double). Exact registration/description and unit family: RegisterInput( &a_referenceWavelength_nm , InputOptions( "referenceWavelength" , "Reference Wavelength" , "Reference wavelength associated with r0." , false , glue::Units::DISTANCE(), "nm", "nm" ) ) */
            }
            attribute screenHorizontalVelocity : Real {
                doc /* Native input screenHorizontalVelocity -> a_screenHorizontalVelocity (double). Exact registration/description and unit family: RegisterInput( &a_screenHorizontalVelocity , InputOptions( "screenHorizontalVelocity" , "Screen Horizontal Velocity" , "Horizontal drift velocity of the phase screen (Taylor frozen-flow) [m/s]." , false , glue::Units::VELOCITY(), "m/s", "m/s" ) ) */
            }
            attribute screenVerticalVelocity : Real {
                doc /* Native input screenVerticalVelocity -> a_screenVerticalVelocity (double). Exact registration/description and unit family: RegisterInput( &a_screenVerticalVelocity , InputOptions( "screenVerticalVelocity" , "Screen Vertical Velocity" , "Vertical drift velocity of the phase screen (Taylor frozen-flow) [m/s]." , false , glue::Units::VELOCITY(), "m/s", "m/s" ) ) */
            }
            attribute seed : Integer {
                doc /* Native input seed -> a_seed (std::uint64_t). Exact registration/description and unit family: RegisterInput( &a_seed , InputOptions( "seed" , "RNG Seed" , "Explicit synthesis seed, including legacy zero; when omitted, inherit a stream from the Glue executor seed." , false ) ) */
            }
            attribute layerDz : Real {
                doc /* Native input layerDz -> a_layerDz (double). Exact registration/description and unit family: RegisterInput( &a_layerDz , InputOptions( "layerDz" , "Layer Δz" , "Axial distance from the previous plane to this thin screen [m]." , false , glue::Units::DISTANCE() ) ) */
            }
            attribute recordPhase : Boolean {
                doc /* Native input recordPhase -> a_recordPhase (bool). Exact registration/description and unit family: RegisterInput( &a_recordPhase , InputOptions( "recordPhase" , "Record Phase" , "If true, append the phase plane to a binary dump file every update." , false ) ) */
            }
            attribute outputFilename : String {
                doc /* Native input outputFilename -> a_outputFilename (std::string). Exact registration/description and unit family: RegisterInput( &a_outputFilename , InputOptions( "outputFilename" , "Phase Dump Filename" , "Relative filename for phase dumps (e.g., \"phase_screen.bin\")." , false ) ) */
            }
            attribute observed_phaseRms : Real;
            attribute observed_phaseMean : Real;
            attribute observed_advectsampleLengthXPx : Real;
            attribute observed_advectsampleLengthYPx : Real;
            attribute observed_regenCount : Integer;
            ref part motion : ScreenMotionApi [0..1];
            action AdvanceTo {
                doc /* Native C++ signature: void AdvanceTo(double time_s); source src/glue/models/optics/PhaseScreen.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action GetReferenceWavelength_nm :>> PhasePerturbation::GetReferenceWavelength_nm, PhaseRealization::GetReferenceWavelength_nm {
                doc /* Native C++ signature: double GetReferenceWavelength_nm() const override; source src/glue/models/optics/PhaseScreen.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real :>> PhasePerturbation::GetReferenceWavelength_nm::result, PhaseRealization::GetReferenceWavelength_nm::result;
            }
            action GetSampleTime_s :>> PhasePerturbation::GetSampleTime_s, PhaseRealization::GetSampleTime_s {
                doc /* Native C++ signature: double GetSampleTime_s() const override; source src/glue/models/optics/PhaseScreen.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real :>> PhasePerturbation::GetSampleTime_s::result, PhaseRealization::GetSampleTime_s::result;
            }
        }
        part def VonKarmanPhaseScreen :> PhaseScreen {
            doc /* Native type Optics::VonKarmanPhaseScreen; src/glue/models/optics/VonKarmanPhaseScreen.hpp:27. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute fourierSeedMode : String {
                doc /* Native input fourierSeedMode -> a_fourierSeedMode (std::string). Exact registration/description and unit family: RegisterInput(&a_fourierSeedMode, InputOptions("fourierSeedMode") .Description("sequential preserves legacy RNG order; frequencyKeyed preserves shared physical Fourier modes across grids of equal physical extent.").Optional()) */
            }
            attribute fourierSeedVersion : Integer {
                doc /* Native input fourierSeedVersion -> a_fourierSeedVersion (std::size_t). Exact registration/description and unit family: RegisterInput(&a_fourierSeedVersion, InputOptions("fourierSeedVersion") .Description("Frequency-keyed algorithm version, currently 1 (ordered SplitMix64 keys and Box-Muller pairs).").Optional()) */
            }
            attribute subharmonicLevels : Integer {
                doc /* Native input subharmonicLevels -> a_subharmonicLevels (std::size_t). Exact registration/description and unit family: RegisterInput(&a_subharmonicLevels, InputOptions("subharmonicLevels") .Description("Low-frequency nested spectral levels, 0 disables completion; validate convergence for the chosen outer scale.").Optional()) */
            }
            attribute subharmonicQuadratureOrder : Integer {
                doc /* Native input subharmonicQuadratureOrder -> a_subharmonicQuadratureOrder (std::size_t). Exact registration/description and unit family: RegisterInput(&a_subharmonicQuadratureOrder, InputOptions("subharmonicQuadratureOrder") .Description("Gauss-Legendre samples per axis in each low-frequency cell, 1, 2 or 3; more samples reduce cell quadrature error.").Optional()) */
            }
            attribute subharmonicCoreCells : Integer {
                doc /* Native input subharmonicCoreCells -> a_subharmonicCoreCells (std::size_t). Exact registration/description and unit family: RegisterInput(&a_subharmonicCoreCells, InputOptions("subharmonicCoreCells") .Description("Central FFT block width replaced by disjoint spectral quadrature: 1, 3, 9, ... cells; values above 1 require enabled completion.").Optional()) */
            }
            attribute L0 : Real {
                doc /* Native input L0 -> a_L0 (double). Exact registration/description and unit family: RegisterInput( &a_L0 , InputOptions( "L0" , "Outer Scale" , "von Kármán outer scale." , false , glue::Units::DISTANCE() ) ) */
            }
            attribute l0 : Real {
                doc /* Native input l0 -> a_l0 (double). Exact registration/description and unit family: RegisterInput( &a_l0 , InputOptions( "l0" , "Inner Scale" , "von Kármán inner scale." , false , glue::Units::DISTANCE() ) ) */
            }
            attribute observed_subharmonicModeCount : Integer;
            ref part fftSolver : FftSolver [1];
        }
        part def PhaseScreenView :> PhasePerturbation, GlueCore::OrderObject {
            doc /* Native type Optics::PhaseScreenView; src/glue/models/optics/PhaseScreenView.hpp:11. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute firstColumn : Integer {
                doc /* Native input firstColumn -> a_firstColumn (std::size_t). Exact registration/description and unit family: RegisterInput(&a_firstColumn,InputOptions("firstColumn").Description("Column of this view's first sample in the realization domain at zero displacement.").Optional()) */
            }
            attribute firstRow : Integer {
                doc /* Native input firstRow -> a_firstRow (std::size_t). Exact registration/description and unit family: RegisterInput(&a_firstRow,InputOptions("firstRow").Optional()) */
            }
            attribute layerDz : Real {
                doc /* Native input layerDz -> a_layerDz (double). Exact registration/description and unit family: RegisterInput(&a_layerDz,InputOptions("layerDz","Layer distance", "Axial distance from the preceding optical plane to this view.",false,glue::Units::DISTANCE())) */
            }
            attribute observed_sampleTime_s : Real;
            ref part realization : PhaseRealization [1];
        }
        abstract part def ScreenMotion :> ScreenMotionApi, GlueCore::Object {
            doc /* Native type Optics::ScreenMotion; src/glue/models/optics/ScreenMotion.hpp:8. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute timeOrigin : Real {
                doc /* Native input timeOrigin -> a_timeOrigin (double). Exact registration/description and unit family: RegisterInput(&a_timeOrigin, InputOptions("timeOrigin", "Time origin", "Origin of motion time.", false, glue::Units::TIME())) */
            }
            attribute initialX : Real {
                doc /* Native input initialX -> a_initialX (double). Exact registration/description and unit family: RegisterInput(&a_initialX, InputOptions("initialX", "Initial x", "Position at time origin.", false, glue::Units::DISTANCE())) */
            }
            attribute initialY : Real {
                doc /* Native input initialY -> a_initialY (double). Exact registration/description and unit family: RegisterInput(&a_initialY, InputOptions("initialY", "Initial y", "Position at time origin.", false, glue::Units::DISTANCE())) */
            }
            action PositionAt {
                doc /* Native C++ signature: virtual ScreenPosition PositionAt(double time_s) const = 0; source src/glue/models/api/optics/ScreenMotion.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def ConstantScreenMotion :> ScreenMotion {
            doc /* Native type Optics::ConstantScreenMotion; src/glue/models/optics/ScreenMotion.hpp:16. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute velocityX : Real {
                doc /* Native input velocityX -> a_velocityX (double). Exact registration/description and unit family: RegisterInput(&a_velocityX, InputOptions("velocityX", "Velocity x", "Constant translation.", false, glue::Units::VELOCITY())) */
            }
            attribute velocityY : Real {
                doc /* Native input velocityY -> a_velocityY (double). Exact registration/description and unit family: RegisterInput(&a_velocityY, InputOptions("velocityY", "Velocity y", "Constant translation.", false, glue::Units::VELOCITY())) */
            }
        }
        part def VelocityHistoryMotion :> ScreenMotion {
            doc /* Native type Optics::VelocityHistoryMotion; src/glue/models/optics/ScreenMotion.hpp:25. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute times : Real [*] ordered {
                doc /* Native input times -> a_times (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_times, InputOptions("times").Description("Strictly increasing knot times in seconds relative to timeOrigin, starting at zero.").Required()) */
            }
            attribute velocityX : Real [*] ordered {
                doc /* Native input velocityX -> a_velocityX (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_velocityX, InputOptions("velocityX").Description("X velocities in m/s at each knot; held constant outside the table.").Required()) */
            }
            attribute velocityY : Real [*] ordered {
                doc /* Native input velocityY -> a_velocityY (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_velocityY, InputOptions("velocityY").Description("Y velocities in m/s at each knot; held constant outside the table.").Required()) */
            }
        }
        abstract part def CameraModel :> CameraModelApi, GlueCore::OrderObject {
            doc /* Native type Optics::CameraModel; src/glue/models/optics/CameraModel.hpp:11. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute exposure : Real {
                doc /* Native input exposure -> a_exposure (double). Exact registration/description and unit family: RegisterInput(&a_exposure,InputOptions("exposure","Exposure","Optical exposure duration.",false,glue::Units::TIME())) */
            }
            attribute electronsPerIrradiance : Real {
                doc /* Native input electronsPerIrradiance -> a_electronsPerIrradiance (double). Exact registration/description and unit family: RegisterInput(&a_electronsPerIrradiance,InputOptions("electronsPerIrradiance").Description("Legacy exposure- and area-integrated conversion before QE.").Optional()) */
            }
            attribute adcBits : Integer {
                doc /* Native input adcBits -> a_adcBits (std::uint32_t). Exact registration/description and unit family: RegisterInput(&a_adcBits,InputOptions("adcBits").Description("Output code depth; zero selects detector native depth.").Optional()) */
            }
            attribute samplingMode : String {
                doc /* Native input samplingMode -> a_samplingMode (std::string). Exact registration/description and unit family: RegisterInput(&a_samplingMode,InputOptions("samplingMode").Description("instant (legacy endpoint), midpoint, or integrated (trapezoidal exposure quadrature).").Optional()) */
            }
            attribute frameRate : Real {
                doc /* Native input frameRate -> a_frameRate (double). Exact registration/description and unit family: RegisterInput(&a_frameRate,InputOptions("frameRate").Description("Acquisitions per second; zero uses the Glue update rate.").Optional()) */
            }
            attribute acquisitionStart : Real {
                doc /* Native input acquisitionStart -> a_acquisitionStart (double). Exact registration/description and unit family: RegisterInput(&a_acquisitionStart,InputOptions("acquisitionStart","First acquisition","Start of the first exposure.",false,glue::Units::TIME())) */
            }
            attribute framePoolCapacity : Integer {
                doc /* Native input framePoolCapacity -> a_framePoolCapacity (std::size_t). Exact registration/description and unit family: RegisterInput(&a_framePoolCapacity,InputOptions("framePoolCapacity").Description("Maximum retained immutable camera frames.").Optional()) */
            }
            attribute writeImagePlane : Boolean {
                doc /* Native input writeImagePlane -> a_writeImagePlane (bool). Exact registration/description and unit family: RegisterInput(&a_writeImagePlane,InputOptions("writeImagePlane").Optional()) */
            }
            attribute outputFilename : String {
                doc /* Native input outputFilename -> a_outputFilename (std::string). Exact registration/description and unit family: RegisterInput(&a_outputFilename,InputOptions("outputFilename").Optional()) */
            }
            attribute writeExposureIrradiance : Boolean {
                doc /* Native input writeExposureIrradiance -> a_writeExposureIrradiance (bool). Exact registration/description and unit family: RegisterInput(&a_writeExposureIrradiance,InputOptions("writeExposureIrradiance").Description("Record the sampled optical exposure before detector noise and quantization.").Optional()) */
            }
            attribute exposureIrradianceFilename : String {
                doc /* Native input exposureIrradianceFilename -> a_exposureIrradianceFilename (std::string). Exact registration/description and unit family: RegisterInput(&a_exposureIrradianceFilename,InputOptions("exposureIrradianceFilename").Optional()) */
            }
            attribute observed_frameGeneration : Integer;
            attribute observed_meanElectrons : Real;
            attribute observed_saturationFraction : Real;
            attribute observed_fullWellFraction : Real;
            ref part propagation : FieldSourceApi [1];
            port fieldIn : ~FieldPort;
            port cameraOut : CameraPort;
            action GetGrid {
                doc /* Native C++ signature: virtual GridSpec GetGrid() const; source src/glue/models/api/optics/CameraModel.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetExposure_s {
                doc /* Native C++ signature: virtual double GetExposure_s() const; source src/glue/models/api/optics/CameraModel.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetAdcBits {
                doc /* Native C++ signature: virtual std::uint32_t GetAdcBits() const; source src/glue/models/api/optics/CameraModel.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Integer;
            }
            action GetCameraFrame {
                doc /* Native C++ signature: virtual std::shared_ptr<const CameraFrame> GetCameraFrame() const; source src/glue/models/api/optics/CameraModel.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetImagePlane {
                doc /* Native C++ signature: virtual std::shared_ptr<SampledPlane2D> GetImagePlane() const; source src/glue/models/api/optics/CameraModel.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetComputeCounters {
                doc /* Native C++ signature: virtual ComputeCounters GetComputeCounters() const; source src/glue/models/api/optics/CameraModel.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def PhysicalCamera :> CameraModel {
            doc /* Native type Optics::PhysicalCamera; src/glue/models/optics/PhysicalCamera.hpp:9. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute fpaColumns : Integer {
                doc /* Native input fpaColumns -> a_fpaColumns (std::size_t). Exact registration/description and unit family: RegisterInput(&a_fpaColumns,InputOptions("fpaColumns").Description("Sensor columns; zero adopts upstream count.").Optional()) */
            }
            attribute fpaRows : Integer {
                doc /* Native input fpaRows -> a_fpaRows (std::size_t). Exact registration/description and unit family: RegisterInput(&a_fpaRows,InputOptions("fpaRows").Description("Sensor rows; zero adopts upstream count.").Optional()) */
            }
            attribute geometryMode : String {
                doc /* Native input geometryMode -> a_geometryMode (std::string). Exact registration/description and unit family: RegisterInput(&a_geometryMode,InputOptions("geometryMode").Description("fullField (legacy) or physical pixel geometry.").Optional()) */
            }
            attribute signalMode : String {
                doc /* Native input signalMode -> a_signalMode (std::string). Exact registration/description and unit family: RegisterInput(&a_signalMode,InputOptions("signalMode").Description("legacy calibration or physical photon conversion.").Optional()) */
            }
            attribute pixelPitchX : Real {
                doc /* Native input pixelPitchX -> a_pixelPitchX (double). Exact registration/description and unit family: RegisterInput(&a_pixelPitchX,InputOptions("pixelPitchX","Pixel pitch x","Zero uses detector nominal pitch.",false,glue::Units::DISTANCE())) */
            }
            attribute pixelPitchY : Real {
                doc /* Native input pixelPitchY -> a_pixelPitchY (double). Exact registration/description and unit family: RegisterInput(&a_pixelPitchY,InputOptions("pixelPitchY","Pixel pitch y","Zero uses detector nominal pitch.",false,glue::Units::DISTANCE())) */
            }
            attribute centerX : Real {
                doc /* Native input centerX -> a_centerX (double). Exact registration/description and unit family: RegisterInput(&a_centerX,InputOptions("centerX","Sensor center x","Sensor-center offset in the optical plane.",false,glue::Units::DISTANCE())) */
            }
            attribute centerY : Real {
                doc /* Native input centerY -> a_centerY (double). Exact registration/description and unit family: RegisterInput(&a_centerY,InputOptions("centerY","Sensor center y","Sensor-center offset in the optical plane.",false,glue::Units::DISTANCE())) */
            }
            ref part detectorCore : DetectorCoreApi [1];
        }
        part def DetectorCore :> DetectorCoreApi, GlueCore::Object {
            doc /* Native type Optics::DetectorCore; src/glue/models/optics/DetectorCore.hpp:81. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute seed : Integer {
                doc /* Native input seed -> a_seed (std::uint64_t). Exact registration/description and unit family: RegisterInput(&a_seed, InputOptions("seed").Description("Explicit detector noise seed, including zero; when omitted, inherit a stream from the Glue executor seed.").Optional()) */
            }
            attribute independentFixedPatternSeed : Boolean {
                doc /* Native input independentFixedPatternSeed -> a_independentFixedPatternSeed (bool). Exact registration/description and unit family: RegisterInput(&a_independentFixedPatternSeed, InputOptions("independentFixedPatternSeed").Description( "Use a separate fixedPatternSeed for persistent detector maps; false preserves the legacy shared noise stream.").Optional()) */
            }
            attribute fixedPatternSeed : Integer {
                doc /* Native input fixedPatternSeed -> a_fixedPatternSeed (std::uint64_t). Exact registration/description and unit family: RegisterInput(&a_fixedPatternSeed, InputOptions("fixedPatternSeed").Description( "PRNU, DSNU and column-FPN seed when independentFixedPatternSeed is true; zero is a valid seed.").Optional()) */
            }
            attribute pixelPitch_m : Real {
                doc /* Native input pixelPitch_m -> a_pixelPitch_m (double). Exact registration/description and unit family: RegisterInput( &a_pixelPitch_m, InputOptions( "pixelPitch_m", "Pixel Pitch [m]", "Sensor pixel pitch in meters.", false ) ) */
            }
            attribute qe : Real {
                doc /* Native input qe -> a_qe (double). Exact registration/description and unit family: RegisterInput( &a_qe, InputOptions( "qe", "Quantum Efficiency", "Sensor quantum efficiency [0–1].", false ) ) */
            }
            attribute fullWell_e : Real {
                doc /* Native input fullWell_e -> a_fullWell_e (double). Exact registration/description and unit family: RegisterInput( &a_fullWell_e, InputOptions( "fullWell_e", "Full-Well Capacity [e-]", "Sensor full-well capacity in electrons.", false ) ) */
            }
            attribute readNoise_e : Real {
                doc /* Native input readNoise_e -> a_readNoise_e (double). Exact registration/description and unit family: RegisterInput( &a_readNoise_e, InputOptions( "readNoise_e", "Read Noise RMS [e-]", "Read noise in electrons RMS.", false ) ) */
            }
            attribute darkCurrent_e_s : Real {
                doc /* Native input darkCurrent_e_s -> a_darkCurrent_e_s (double). Exact registration/description and unit family: RegisterInput( &a_darkCurrent_e_s, InputOptions( "darkCurrent_e_s", "Dark Current [e-/pix/s]", "Dark current in electrons per pixel per second.", false ) ) */
            }
            attribute nativeAdcBits : Integer {
                doc /* Native input nativeAdcBits -> a_nativeAdcBits (std::uint32_t). Exact registration/description and unit family: RegisterInput( &a_nativeAdcBits, InputOptions( "nativeAdcBits", "Native ADC Bits", "Native ADC bit depth (e.g., 12).", false ) ) */
            }
            attribute prnuSigma : Real {
                doc /* Native input prnuSigma -> a_prnuSigma (double). Exact registration/description and unit family: RegisterInput( &a_prnuSigma, InputOptions( "prnuSigma", "PRNU Sigma [fraction]", "Pixel response non-uniformity sigma as a fraction of mean gain.", false ) ) */
            }
            attribute dsnuSigma_e : Real {
                doc /* Native input dsnuSigma_e -> a_dsnuSigma_e (double). Exact registration/description and unit family: RegisterInput( &a_dsnuSigma_e, InputOptions( "dsnuSigma_e", "DSNU Sigma [e-]", "Dark signal non-uniformity sigma in electrons.", false ) ) */
            }
            attribute adcBiasAdu : Real {
                doc /* Native input adcBiasAdu -> a_adcBiasAdu (double). Exact registration/description and unit family: RegisterInput( &a_adcBiasAdu, InputOptions( "adcBiasAdu", "ADC Bias [ADU]", "ADC bias pedestal in raw counts (ADU).", false ) ) */
            }
            attribute diffusionSigmaPx : Real {
                doc /* Native input diffusionSigmaPx -> a_diffusionSigmaPx (double). Exact registration/description and unit family: RegisterInput( &a_diffusionSigmaPx, InputOptions( "diffusionSigmaPx", "Diffusion Sigma [pixels]", "Charge diffusion sigma in pixel units (0 disables diffusion).", false ) ) */
            }
            attribute columnFpnSigma : Real {
                doc /* Native input columnFpnSigma -> a_columnFpnSigma (double). Exact registration/description and unit family: RegisterInput( &a_columnFpnSigma, InputOptions( "columnFpnSigma", "Column FPN Sigma [fraction]", "Column fixed-pattern gain sigma as a fraction of mean gain.", false ) ) */
            }
            attribute ambientIrradiance : Real {
                doc /* Native input ambientIrradiance -> a_ambientIrradiance (double). Exact registration/description and unit family: RegisterInput( &a_ambientIrradiance, InputOptions( "ambientIrradiance", "Ambient Irradiance", "Uniform ambient irradiance incident on the sensor " "(same units as beam irradiance).", false ) ) */
            }
            attribute fluoroFreq_Hz : Real {
                doc /* Native input fluoroFreq_Hz -> a_fluoroFreq_Hz (double). Exact registration/description and unit family: RegisterInput( &a_fluoroFreq_Hz, InputOptions( "fluoroFreq_Hz", "Fluorescent Flicker Frequency [Hz]", "Fluorescent/LED flicker frequency (e.g., 100–120 Hz).", false ) ) */
            }
            attribute fluoroModAmp : Real {
                doc /* Native input fluoroModAmp -> a_fluoroModAmp (double). Exact registration/description and unit family: RegisterInput( &a_fluoroModAmp, InputOptions( "fluoroModAmp", "Fluorescent Modulation Depth", "Fluorescent modulation depth (0–1).", false ) ) */
            }
            attribute fluoroPhase_rad : Real {
                doc /* Native input fluoroPhase_rad -> a_fluoroPhase_rad (double). Exact registration/description and unit family: RegisterInput( &a_fluoroPhase_rad, InputOptions( "fluoroPhase_rad", "Fluorescent Phase [rad]", "Fluorescent flicker phase offset [radians].", false ) ) */
            }
            port calibrationIn : ~CalibrationPort;
            action ClaimSensor {
                doc /* Native C++ signature: virtual void ClaimSensor(const void* owner); source src/glue/models/api/optics/DetectorCore.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action ReleaseSensor {
                doc /* Native C++ signature: virtual void ReleaseSensor(const void* owner); source src/glue/models/api/optics/DetectorCore.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action GetPixelPitch_m {
                doc /* Native C++ signature: virtual double GetPixelPitch_m() const; source src/glue/models/api/optics/DetectorCore.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action IsPixelPitchExplicit {
                doc /* Native C++ signature: virtual bool IsPixelPitchExplicit() const; source src/glue/models/api/optics/DetectorCore.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Boolean;
            }
            action GetReadoutStats {
                doc /* Native C++ signature: virtual DetectorReadoutStats GetReadoutStats() const; source src/glue/models/api/optics/DetectorCore.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetNativeAdcBits {
                doc /* Native C++ signature: virtual std::uint32_t GetNativeAdcBits() const; source src/glue/models/api/optics/DetectorCore.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Integer;
            }
            action GetFullWellElectrons {
                doc /* Native C++ signature: virtual double GetFullWellElectrons() const; source src/glue/models/api/optics/DetectorCore.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action GetQuantumEfficiency {
                doc /* Native C++ signature: virtual double GetQuantumEfficiency() const; source src/glue/models/api/optics/DetectorCore.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action IrradianceToCounts {
                doc /* Native C++ signature: virtual void IrradianceToCounts( const SampledPlane2D &irradiancePlane, SampledPlane2D &countsPlane, double exposure_s, double electronsPerIrradiance, double timestamp_s ) const = 0; source src/glue/models/api/optics/DetectorCore.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
        }
        part def LensletGeometry :> LensletGeometryApi, GlueCore::Object {
            doc /* Native type Optics::LensletGeometry; src/glue/models/optics/LensletArray.hpp:7. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute columns : Integer {
                doc /* Native input columns -> m_layout.columns (std::size_t). Exact registration/description and unit family: RegisterInput(&m_layout.columns,InputOptions("columns").Required()) */
            }
            attribute rows : Integer {
                doc /* Native input rows -> m_layout.rows (std::size_t). Exact registration/description and unit family: RegisterInput(&m_layout.rows,InputOptions("rows").Required()) */
            }
            attribute pitchX_m : Real {
                doc /* Native input pitchX_m -> m_layout.pitchX_m (double). Exact registration/description and unit family: RegisterInput(&m_layout.pitchX_m,InputOptions("pitchX_m").Required()) */
            }
            attribute pitchY_m : Real {
                doc /* Native input pitchY_m -> m_layout.pitchY_m (double). Exact registration/description and unit family: RegisterInput(&m_layout.pitchY_m,InputOptions("pitchY_m").Required()) */
            }
            attribute focalLength_m : Real {
                doc /* Native input focalLength_m -> m_layout.focalLength_m (double). Exact registration/description and unit family: RegisterInput(&m_layout.focalLength_m,InputOptions("focalLength_m").Required()) */
            }
            attribute centerX_m : Real {
                doc /* Native input centerX_m -> m_layout.centerX_m (double). Exact registration/description and unit family: RegisterInput(&m_layout.centerX_m,InputOptions("centerX_m").Optional()) */
            }
            attribute centerY_m : Real {
                doc /* Native input centerY_m -> m_layout.centerY_m (double). Exact registration/description and unit family: RegisterInput(&m_layout.centerY_m,InputOptions("centerY_m").Optional()) */
            }
            attribute fillFactor : Real {
                doc /* Native input fillFactor -> m_layout.fillFactor (double). Exact registration/description and unit family: RegisterInput(&m_layout.fillFactor,InputOptions("fillFactor").Description("Linear clear width / lenslet pitch in each direction.").Optional()) */
            }
            action GetLayout {
                doc /* Native C++ signature: virtual LensletLayout GetLayout() const = 0; source src/glue/models/api/optics/LensletGeometry.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def LensletArray :> BeamPropagation {
            doc /* Native type Optics::LensletArray; src/glue/models/optics/LensletArray.hpp:18. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            ref part geometry : LensletGeometryApi [1];
        }
        abstract part def WavefrontSensor :> WavefrontSensorApi, GlueCore::OrderObject {
            doc /* Native type Optics::WavefrontSensor; src/glue/models/optics/WavefrontSensor.hpp:8. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute referencePlane : String {
                doc /* Native input referencePlane -> a_referencePlane (std::string). Exact registration/description and unit family: RegisterInput(&a_referencePlane,InputOptions("referencePlane").Description("Optical input plane represented by the calibrated measurements.").Required()) */
            }
            attribute calibration : String {
                doc /* Native input calibration -> a_calibration (std::string). Exact registration/description and unit family: RegisterInput(&a_calibration,InputOptions("calibration").Description("Identity of the sensor calibration, independent of its runtime name.").Required()) */
            }
            action GetMeasurement {
                doc /* Native C++ signature: virtual std::shared_ptr<const WavefrontMeasurement> GetMeasurement() const = 0; source src/glue/models/api/optics/WavefrontSensor.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def ShackHartmannWfs :> WavefrontSensor, SlopeSensor, CentroidPrescriptionSource {
            doc /* Native type Optics::ShackHartmannWfs; src/glue/models/optics/ShackHartmannWfs.hpp:35. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute biasAdu : Real {
                doc /* Native input biasAdu -> m_calibration.biasAdu (double). Exact registration/description and unit family: RegisterInput(&m_calibration.biasAdu,InputOptions("biasAdu").Optional()) */
            }
            attribute backgroundAdu : Real {
                doc /* Native input backgroundAdu -> m_calibration.backgroundAdu (double). Exact registration/description and unit family: RegisterInput(&m_calibration.backgroundAdu,InputOptions("backgroundAdu").Optional()) */
            }
            attribute electronsPerAdu : Real {
                doc /* Native input electronsPerAdu -> m_calibration.electronsPerAdu (double). Exact registration/description and unit family: RegisterInput(&m_calibration.electronsPerAdu,InputOptions("electronsPerAdu").Required()) */
            }
            attribute readNoiseElectrons : Real {
                doc /* Native input readNoiseElectrons -> m_calibration.readNoiseElectrons (double). Exact registration/description and unit family: RegisterInput(&m_calibration.readNoiseElectrons,InputOptions("readNoiseElectrons").Optional()) */
            }
            attribute minimumFluxAdu : Real {
                doc /* Native input minimumFluxAdu -> m_calibration.minimumFluxAdu (double). Exact registration/description and unit family: RegisterInput(&m_calibration.minimumFluxAdu,InputOptions("minimumFluxAdu").Optional()) */
            }
            attribute varianceFloor : Real {
                doc /* Native input varianceFloor -> m_calibration.varianceFloor (double). Exact registration/description and unit family: RegisterInput(&m_calibration.varianceFloor,InputOptions("varianceFloor").Optional()) */
            }
            attribute maximumLinearAdu : Real {
                doc /* Native input maximumLinearAdu -> m_calibration.maximumLinearAdu (double). Exact registration/description and unit family: RegisterInput(&m_calibration.maximumLinearAdu,InputOptions("maximumLinearAdu").Description( "Measured count limit at which pixels are invalid for centroiding; zero uses ADC max. Supports full-well or linearity limits below ADC clipping.").Optional()) */
            }
            attribute referenceX_m : Real [*] ordered {
                doc /* Native input referenceX_m -> m_calibration.referenceX_m (std::vector<double>). Exact registration/description and unit family: RegisterInput(&m_calibration.referenceX_m,InputOptions("referenceX_m").Optional()) */
            }
            attribute referenceY_m : Real [*] ordered {
                doc /* Native input referenceY_m -> m_calibration.referenceY_m (std::vector<double>). Exact registration/description and unit family: RegisterInput(&m_calibration.referenceY_m,InputOptions("referenceY_m").Optional()) */
            }
            attribute enabledSubapertures : Integer [*] ordered {
                doc /* Native input enabledSubapertures -> m_calibration.enabledSubapertures (std::vector<int>). Exact registration/description and unit family: RegisterInput(&m_calibration.enabledSubapertures,InputOptions("enabledSubapertures").Description( "Fixed calibrated lenslet mask in row-major order, 0 disabled and 1 enabled; empty enables all.").Optional()) */
            }
            attribute observed_ValidSubapFraction : Real;
            ref part camera : CameraModelApi [1];
            ref part geometry : LensletGeometryApi [1];
            port cameraIn : ~CameraPort;
            port calibrationIn : ~CalibrationPort;
            attribute centroidWindowFractionX : Real [0..1] {
                doc /* Native input centroidWindowFractionX; Detector centroid window width as a fraction of lenslet pitch; changing processing requires fresh calibration. (Optional). Native type double. */
            }
            attribute centroidWindowFractionY : Real [0..1] {
                doc /* Native input centroidWindowFractionY; centroidWindowFractionY (Optional). Native type double. */
            }
            attribute centroidWeightSigmaFractionX : Real [0..1] {
                doc /* Native input centroidWeightSigmaFractionX; Fixed Gaussian centroid weight sigma relative to lenslet pitch; zero is uniform. Its processing identity is appended to nondefault calibration IDs. (Optional). Native type double. */
            }
            attribute centroidWeightSigmaFractionY : Real [0..1] {
                doc /* Native input centroidWeightSigmaFractionY; centroidWeightSigmaFractionY (Optional). Native type double. */
            }
        }
        abstract part def PhaseReconstructor :> PhaseReconstructorApi, GlueCore::OrderObject {
            doc /* Native type Optics::PhaseReconstructor; src/glue/models/optics/PhaseReconstructor.hpp:9. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            port estimateOut : EstimatePort;
            action GetEstimate {
                doc /* Native C++ signature: virtual std::shared_ptr<const WavefrontEstimate> GetEstimate() const = 0; source src/glue/models/api/optics/PhaseReconstructor.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def WeightedLeastSquaresReconstructor :> PhaseReconstructor {
            doc /* Native Optics::WeightedLeastSquaresReconstructor; src/glue/models/optics/PhaseReconstructor.hpp.
                Efficient linear reconstruction from measured slopes, with uniform or measurement-variance weighting.
                Appropriate when the calibrated slope response and selected phase basis describe the measurements.
                Centroid compression discards detector-image information; omitted modes and illumination-dependent
                spot changes can bias the estimate. Full column rank does not establish phase accuracy. */
            attribute referencePlane : String {
                doc /* Native input referencePlane -> a_referencePlane (std::string). Exact registration/description and unit family: RegisterInput(&a_referencePlane,InputOptions("referencePlane").Required()) */
            }
            attribute calibration : String {
                doc /* Native input calibration -> a_calibration (std::string). Exact registration/description and unit family: RegisterInput(&a_calibration,InputOptions("calibration").Required()) */
            }
            attribute reconstructionIdentity : String {
                doc /* Native input reconstructionIdentity -> a_reconstructionIdentity (std::string). Exact registration/description and unit family: RegisterInput(&a_reconstructionIdentity,InputOptions("reconstructionIdentity").Description( "Optional external calibration-bundle ID, distinct from sensor calibration. Its producer must fingerprint response, basis, geometry, wavelength and solver settings. Default derives a stable configuration fingerprint.").Optional()) */
            }
            attribute regularization : Real {
                doc /* Native input regularization -> a_regularization (double). Exact registration/description and unit family: RegisterInput(&a_regularization,InputOptions("regularization").Description( "Ridge strength relative to the mean diagonal of A^T W A; zero is unregularized LS.").Optional()) */
            }
            attribute processingLatency_s : Real {
                doc /* Native input processingLatency_s -> a_processingLatency_s (double). Exact registration/description and unit family: RegisterInput(&a_processingLatency_s,InputOptions("processingLatency_s").Description( "Delay after the solve starts; results publish on the first Glue tick at or after this delay.").Optional()) */
            }
            attribute maxPending : Integer {
                doc /* Native input maxPending -> a_maxPending (std::size_t). Exact registration/description and unit family: RegisterInput(&a_maxPending,InputOptions("maxPending").Optional()) */
            }
            attribute response : Real [*] ordered {
                doc /* Native input response -> a_response (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_response,InputOptions("response").Description( "Optional calibrated slope response (1/m), row-major [x0,y0,x1,y1,...] by OPD modes. Default uniformly averages analytical basis gradients.").Optional()) */
            }
            ref part sensor : SlopeSensor [1];
            ref part basis : WavefrontBasisApi [1];
            port slopesIn : ~SlopePort;
            port calibrationIn : ~CalibrationPort;
            attribute weightingPolicy : String [0..1] {
                doc /* Native input weightingPolicy; MEASUREMENT_VARIANCE (default) uses inverse measured variances; UNIFORM fits valid slope rows equally. Labels are case insensitive. UNIFORM reports reducedChiSquared as unavailable (NaN). (Optional). Native type string. */
            }
        }
        abstract part def WavefrontBasis :> WavefrontBasisApi, GlueCore::Object {
            doc /* Native type Optics::WavefrontBasis; src/glue/models/optics/WavefrontBasis.hpp:8. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            action Identity {
                doc /* Native C++ signature: virtual std::string Identity() const = 0; source src/glue/models/api/optics/WavefrontBasis.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action Size {
                doc /* Native C++ signature: virtual std::size_t Size() const = 0; source src/glue/models/api/optics/WavefrontBasis.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Integer;
            }
            action Value {
                doc /* Native C++ signature: virtual double Value(std::size_t mode,double x_m,double y_m) const = 0; source src/glue/models/api/optics/WavefrontBasis.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out attribute result : Real;
            }
            action AverageGradient {
                doc /* Native C++ signature: virtual std::array<double,2> AverageGradient(std::size_t mode,double x_m,double y_m, double widthX_m,double widthY_m) const = 0; source src/glue/models/api/optics/WavefrontBasis.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def PolynomialWavefrontBasis :> WavefrontBasis {
            doc /* Native type Optics::PolynomialWavefrontBasis; src/glue/models/optics/WavefrontBasis.hpp:11. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute degree : Integer {
                doc /* Native input degree -> a_degree (std::size_t). Exact registration/description and unit family: RegisterInput(&a_degree,InputOptions("degree").Description("Total polynomial degree 1..4, excluding piston.").Optional()) */
            }
            attribute radius_m : Real {
                doc /* Native input radius_m -> a_radius_m (double). Exact registration/description and unit family: RegisterInput(&a_radius_m,InputOptions("radius_m").Required()) */
            }
            attribute centerX_m : Real {
                doc /* Native input centerX_m -> a_centerX_m (double). Exact registration/description and unit family: RegisterInput(&a_centerX_m,InputOptions("centerX_m").Optional()) */
            }
            attribute centerY_m : Real {
                doc /* Native input centerY_m -> a_centerY_m (double). Exact registration/description and unit family: RegisterInput(&a_centerY_m,InputOptions("centerY_m").Optional()) */
            }
        }
        part def ZernikeWavefrontBasis :> WavefrontBasis {
            doc /* Native type Optics::ZernikeWavefrontBasis; src/glue/models/optics/WavefrontBasis.hpp:31. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute degree : Integer {
                doc /* Native input degree -> a_degree (std::size_t). Exact registration/description and unit family: RegisterInput(&a_degree,InputOptions("degree").Description("Maximum radial order 1..12, piston omitted.").Optional()) */
            }
            attribute radius_m : Real {
                doc /* Native input radius_m -> a_radius_m (double). Exact registration/description and unit family: RegisterInput(&a_radius_m,InputOptions("radius_m").Required()) */
            }
            attribute centerX_m : Real {
                doc /* Native input centerX_m -> a_centerX_m (double). Exact registration/description and unit family: RegisterInput(&a_centerX_m,InputOptions("centerX_m").Optional()) */
            }
            attribute centerY_m : Real {
                doc /* Native input centerY_m -> a_centerY_m (double). Exact registration/description and unit family: RegisterInput(&a_centerY_m,InputOptions("centerY_m").Optional()) */
            }
        }
        part def GaussianInfluenceBasis :> WavefrontBasis {
            doc /* Native type Optics::GaussianInfluenceBasis; src/glue/models/optics/WavefrontBasis.hpp:57. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute columns : Integer {
                doc /* Native input columns -> a_columns (std::size_t). Exact registration/description and unit family: RegisterInput(&a_columns,InputOptions("columns").Optional()) */
            }
            attribute rows : Integer {
                doc /* Native input rows -> a_rows (std::size_t). Exact registration/description and unit family: RegisterInput(&a_rows,InputOptions("rows").Optional()) */
            }
            attribute pitch_m : Real {
                doc /* Native input pitch_m -> a_pitch_m (double). Exact registration/description and unit family: RegisterInput(&a_pitch_m,InputOptions("pitch_m").Required()) */
            }
            attribute sigma_m : Real {
                doc /* Native input sigma_m -> a_sigma_m (double). Exact registration/description and unit family: RegisterInput(&a_sigma_m,InputOptions("sigma_m").Required()) */
            }
            attribute centerX_m : Real {
                doc /* Native input centerX_m -> a_centerX_m (double). Exact registration/description and unit family: RegisterInput(&a_centerX_m,InputOptions("centerX_m").Optional()) */
            }
            attribute centerY_m : Real {
                doc /* Native input centerY_m -> a_centerY_m (double). Exact registration/description and unit family: RegisterInput(&a_centerY_m,InputOptions("centerY_m").Optional()) */
            }
        }
        abstract part def MirrorCommandSource :> MirrorCommandSourceApi, GlueCore::OrderObject {
            doc /* Native type Optics::MirrorCommandSource; src/glue/models/optics/MirrorControl.hpp:25. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            port commandsOut : CommandPort;
            action GetCommand {
                doc /* Native C++ signature: virtual std::shared_ptr<const MirrorCommandFrame> GetCommand() const = 0; source src/glue/models/api/optics/MirrorControl.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def ScheduledMirrorCommands :> MirrorCommandSource {
            doc /* Native type Optics::ScheduledMirrorCommands; src/glue/models/optics/MirrorControl.hpp:33. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute mirrors : String [*] ordered {
                doc /* Native input mirrors -> a_mirrors (std::vector<std::string>). Exact registration/description and unit family: RegisterInput(&a_mirrors,InputOptions("mirrors").Required()) */
            }
            attribute basisIdentities : String [*] ordered {
                doc /* Native input basisIdentities -> a_basisIdentities (std::vector<std::string>). Exact registration/description and unit family: RegisterInput(&a_basisIdentities,InputOptions("basisIdentities").Required()) */
            }
            attribute sizes : Integer [*] ordered {
                doc /* Native input sizes -> a_sizes (std::vector<std::size_t>). Exact registration/description and unit family: RegisterInput(&a_sizes,InputOptions("sizes").Required()) */
            }
            attribute times_s : Real [*] ordered {
                doc /* Native input times_s -> a_times (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_times,InputOptions("times_s").Description("Increasing nonnegative command times, aligned to this model's Glue ticks.").Optional()) */
            }
            attribute values_m : Real [*] ordered {
                doc /* Native input values_m -> a_values (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_values,InputOptions("values_m").Description("Time-major command rows; columns concatenate recipients in configured order. Empty means flat.").Optional()) */
            }
        }
        abstract part def CommandMapper :> CommandMapperApi, GlueCore::OrderObject {
            doc /* Native type Optics::CommandMapper; src/glue/models/optics/MirrorControl.hpp:47. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            port correctionOut : CorrectionPort;
            action GetCorrection {
                doc /* Native C++ signature: virtual std::shared_ptr<const CommandCorrectionFrame> GetCorrection() const = 0; source src/glue/models/api/optics/MirrorControl.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def LinearCommandMapper :> CommandMapper {
            doc /* Native type Optics::LinearCommandMapper; src/glue/models/optics/MirrorControl.hpp:56. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute planes : String [*] ordered {
                doc /* Native input planes -> a_planes (std::vector<std::string>). Exact registration/description and unit family: RegisterInput(&a_planes,InputOptions("planes").Required()) */
            }
            attribute basisIdentities : String [*] ordered {
                doc /* Native input basisIdentities -> a_basisIdentities (std::vector<std::string>). Exact registration/description and unit family: RegisterInput(&a_basisIdentities,InputOptions("basisIdentities").Required()) */
            }
            attribute calibrations : String [*] ordered {
                doc /* Native input calibrations -> a_calibrations (std::vector<std::string>). Exact registration/description and unit family: RegisterInput(&a_calibrations,InputOptions("calibrations").Required()) */
            }
            attribute reconstructionIdentities : String [*] ordered {
                doc /* Native input reconstructionIdentities -> a_reconstructionIdentities (std::vector<std::string>). Exact registration/description and unit family: RegisterInput(&a_reconstructionIdentities,InputOptions("reconstructionIdentities").Description( "Expected reconstruction operator identities, in estimator order; required for the physical objective.").Optional()) */
            }
            attribute mirrors : String [*] ordered {
                doc /* Native input mirrors -> a_mirrors (std::vector<std::string>). Exact registration/description and unit family: RegisterInput(&a_mirrors,InputOptions("mirrors").Required()) */
            }
            attribute mirrorBasisIdentities : String [*] ordered {
                doc /* Native input mirrorBasisIdentities -> a_mirrorBasisIdentities (std::vector<std::string>). Exact registration/description and unit family: RegisterInput(&a_mirrorBasisIdentities,InputOptions("mirrorBasisIdentities").Required()) */
            }
            attribute sizes : Integer [*] ordered {
                doc /* Native input sizes -> a_sizes (std::vector<std::size_t>). Exact registration/description and unit family: RegisterInput(&a_sizes,InputOptions("sizes").Required()) */
            }
            attribute response : Real [*] ordered {
                doc /* Native input response -> a_response (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_response,InputOptions("response").Description("Row-major measured OPD modes per meter of mirror command; rows concatenate estimator modes, columns concatenate mirror commands.").Required()) */
            }
            attribute reference_m : Real [*] ordered {
                doc /* Native input reference_m -> a_reference (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_reference,InputOptions("reference_m").Description("Measured flat-system OPD reference in estimator order.").Required()) */
            }
            attribute variances_m2 : Real [*] ordered {
                doc /* Native input variances_m2 -> a_variances (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_variances,InputOptions("variances_m2").Description( "Calibrated modal noise variances. Legacy objective uses inverse variance weighting; physical objective uses these only for noise-weighted rank diagnostics.").Optional()) */
            }
            attribute objectivePupilDiameters_m : Real [*] ordered {
                doc /* Native input objectivePupilDiameters_m -> a_objectivePupilDiameters_m (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_objectivePupilDiameters_m,InputOptions("objectivePupilDiameters_m").Description( "Fixed uniform circular pupil diameter for each objective basis; empty preserves the legacy coefficient objective.").Optional()) */
            }
            attribute objectiveCenterX_m : Real [*] ordered {
                doc /* Native input objectiveCenterX_m -> a_objectiveCenterX_m (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_objectiveCenterX_m,InputOptions("objectiveCenterX_m").Optional()) */
            }
            attribute objectiveCenterY_m : Real [*] ordered {
                doc /* Native input objectiveCenterY_m -> a_objectiveCenterY_m (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_objectiveCenterY_m,InputOptions("objectiveCenterY_m").Optional()) */
            }
            attribute objectivePlaneWeights : Real [*] ordered {
                doc /* Native input objectivePlaneWeights -> a_objectivePlaneWeights (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_objectivePlaneWeights,InputOptions("objectivePlaneWeights").Description("Nonnegative fixed plane weights, normalized to sum to one.").Optional()) */
            }
            attribute objectiveSamplesAcross : Integer {
                doc /* Native input objectiveSamplesAcross -> a_objectiveSamplesAcross (std::size_t). Exact registration/description and unit family: RegisterInput(&a_objectiveSamplesAcross,InputOptions("objectiveSamplesAcross").Description("Midpoint quadrature resolution across each circular pupil; verify metric convergence.").Optional()) */
            }
            attribute requireFullAuthority : Boolean {
                doc /* Native input requireFullAuthority -> a_requireFullAuthority (bool). Exact registration/description and unit family: RegisterInput(&a_requireFullAuthority,InputOptions("requireFullAuthority").Description("Reject numerical authority rank loss before regularization; false permits explicit redundant-control experiments.").Optional()) */
            }
            attribute regularization : Real {
                doc /* Native input regularization -> a_regularization (double). Exact registration/description and unit family: RegisterInput(&a_regularization,InputOptions("regularization").Optional()) */
            }
            attribute maxSkew_s : Real {
                doc /* Native input maxSkew_s -> a_maxSkew_s (double). Exact registration/description and unit family: RegisterInput(&a_maxSkew_s,InputOptions("maxSkew_s").Optional()) */
            }
            attribute maxAge_s : Real {
                doc /* Native input maxAge_s -> a_maxAge_s (double). Exact registration/description and unit family: RegisterInput(&a_maxAge_s,InputOptions("maxAge_s").Optional()) */
            }
            attribute observed_PhysicalObjective : Boolean;
            attribute observed_AuthorityNumericalRank : Integer;
            attribute observed_AuthorityQrPivotRatio : Real;
            attribute observed_NoiseDiagnosticsAvailable : Boolean;
            attribute observed_NoiseWeightedNumericalRank : Integer;
            attribute observed_NoiseWeightedQrPivotRatio : Real;
            attribute observed_EstimatedSupportedPupilRms_m : Real;
            attribute observed_PredictedSupportedPupilRms_m : Real;
            ref part estimators : PhaseReconstructorApi [1..*] ordered;
            ref part objectiveBases : WavefrontBasisApi [0..*] ordered;
            port estimateIn : ~EstimatePort [1..*];
            port calibrationIn : ~CalibrationPort;
            action UsesPhysicalObjective {
                doc /* Native C++ signature: bool UsesPhysicalObjective() const; source src/glue/models/optics/MirrorControl.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action AuthorityRank {
                doc /* Native C++ signature: std::size_t AuthorityRank() const; source src/glue/models/optics/MirrorControl.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action AuthorityPivotRatio {
                doc /* Native C++ signature: double AuthorityPivotRatio() const; source src/glue/models/optics/MirrorControl.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action EstimatedSupportedPupilRms_m {
                doc /* Native C++ signature: double EstimatedSupportedPupilRms_m() const; source src/glue/models/optics/MirrorControl.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
            action PredictedSupportedPupilRms_m {
                doc /* Native C++ signature: double PredictedSupportedPupilRms_m() const; source src/glue/models/optics/MirrorControl.hpp. This is a non-executable API signature, not a SysML physics implementation. */
            }
        }
        part def IntegralMirrorController :> MirrorCommandSource {
            doc /* Native type Optics::IntegralMirrorController; src/glue/models/optics/MirrorControl.hpp:94. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute gain : Real {
                doc /* Native input gain -> a_gain (double). Exact registration/description and unit family: RegisterInput(&a_gain,InputOptions("gain").Optional()) */
            }
            attribute leak : Real {
                doc /* Native input leak -> a_leak (double). Exact registration/description and unit family: RegisterInput(&a_leak,InputOptions("leak").Description("Fractional memory loss per accepted correction, in [0,1].").Optional()) */
            }
            attribute commandDelay_s : Real {
                doc /* Native input commandDelay_s -> a_commandDelay_s (double). Exact registration/description and unit family: RegisterInput(&a_commandDelay_s,InputOptions("commandDelay_s").Description("Command application delay, at least one controller tick.").Optional()) */
            }
            attribute maxCommand_m : Real {
                doc /* Native input maxCommand_m -> a_maxCommand_m (double). Exact registration/description and unit family: RegisterInput(&a_maxCommand_m,InputOptions("maxCommand_m").Description("Per-coefficient clamp with conditional integration at the clamp.").Optional()) */
            }
            attribute limitMirrors : String [*] ordered {
                doc /* Native input limitMirrors -> a_limitMirrors (std::vector<std::string>). Exact registration/description and unit family: RegisterInput(&a_limitMirrors,InputOptions("limitMirrors").Description("Optional recipient order for per-actuator controller limits; configure to match surface limits.").Optional()) */
            }
            attribute limitSizes : Integer [*] ordered {
                doc /* Native input limitSizes -> a_limitSizes (std::vector<std::size_t>). Exact registration/description and unit family: RegisterInput(&a_limitSizes,InputOptions("limitSizes").Optional()) */
            }
            attribute commandLimits_m : Real [*] ordered {
                doc /* Native input commandLimits_m -> a_commandLimits_m (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_commandLimits_m,InputOptions("commandLimits_m").Description("Positive symmetric actuator limits concatenated in limitMirrors order; replaces maxCommand_m.").Optional()) */
            }
            ref part mapper : CommandMapperApi [1];
            port correctionIn : ~CorrectionPort;
        }
        abstract part def MirrorSurface :> MirrorSurfaceApi, GlueCore::OrderObject {
            doc /* Native type Optics::MirrorSurface; src/glue/models/optics/DeformableMirror.hpp:9. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            ref part basis : WavefrontBasisApi [1];
            port surfaceOut : SurfacePort;
            action GetSurfaceBasis {
                doc /* Native C++ signature: virtual std::shared_ptr<const WavefrontBasis> GetSurfaceBasis() const = 0; source src/glue/models/api/optics/MirrorControl.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
            action GetSurface {
                doc /* Native C++ signature: virtual std::shared_ptr<const MirrorSurfaceFrame> GetSurface() const = 0; source src/glue/models/api/optics/MirrorControl.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def FirstOrderMirrorSurface :> MirrorSurface {
            doc /* Native type Optics::FirstOrderMirrorSurface; src/glue/models/optics/DeformableMirror.hpp:19. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute mirror : String {
                doc /* Native input mirror -> a_mirror (std::string). Exact registration/description and unit family: RegisterInput(&a_mirror,InputOptions("mirror").Required()) */
            }
            attribute maxHeight_m : Real {
                doc /* Native input maxHeight_m -> a_maxHeight_m (double). Exact registration/description and unit family: RegisterInput(&a_maxHeight_m,InputOptions("maxHeight_m").Description("Symmetric limit on each surface-basis coefficient.").Optional()) */
            }
            attribute settlingTime_s : Real {
                doc /* Native input settlingTime_s -> a_settlingTime_s (double). Exact registration/description and unit family: RegisterInput(&a_settlingTime_s,InputOptions("settlingTime_s").Description("First-order surface response time constant; zero is instantaneous.").Optional()) */
            }
            attribute maxSlew_m_s : Real {
                doc /* Native input maxSlew_m_s -> a_maxSlew_m_s (double). Exact registration/description and unit family: RegisterInput(&a_maxSlew_m_s,InputOptions("maxSlew_m_s").Description("Coefficient slew limit; zero disables it.").Optional()) */
            }
            attribute maxHeights_m : Real [*] ordered {
                doc /* Native input maxHeights_m -> a_maxHeights_m (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_maxHeights_m,InputOptions("maxHeights_m").Description( "Optional symmetric limits for every surface coefficient, replacing maxHeight_m. These are actuator limits, not a bound on the summed surface.").Optional()) */
            }
            attribute settlingTimes_s : Real [*] ordered {
                doc /* Native input settlingTimes_s -> a_settlingTimes_s (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_settlingTimes_s,InputOptions("settlingTimes_s").Description("Optional first-order time constant for every coefficient.").Optional()) */
            }
            attribute maxSlewRates_m_s : Real [*] ordered {
                doc /* Native input maxSlewRates_m_s -> a_maxSlewRates_m_s (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_maxSlewRates_m_s,InputOptions("maxSlewRates_m_s").Description("Optional slew limits for every coefficient; zero disables that coefficient's limit.").Optional()) */
            }
            attribute maxPending : Integer {
                doc /* Native input maxPending -> a_maxPending (std::size_t). Exact registration/description and unit family: RegisterInput(&a_maxPending,InputOptions("maxPending").Optional()) */
            }
            ref part commands : MirrorCommandSourceApi [1];
            port commandsIn : ~CommandPort;
        }
        part def DeformableMirror :> BeamPropagation {
            doc /* Native type Optics::DeformableMirror; src/glue/models/optics/DeformableMirror.hpp:43. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute clearAperture_m : Real {
                doc /* Native input clearAperture_m -> a_clearAperture_m (double). Exact registration/description and unit family: RegisterInput(&a_clearAperture_m,InputOptions("clearAperture_m").Description("Circular diameter at grid origin; zero leaves the sampled aperture open.").Optional()) */
            }
            ref part surface : MirrorSurfaceApi [1];
            port surfaceIn : ~SurfacePort;
        }
        abstract part def FieldMetrics :> FieldMetricSource, GlueCore::OrderObject {
            doc /* Native type Optics::FieldMetrics; src/glue/models/optics/FieldMetrics.hpp:12. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            ref part inputField : FieldSourceApi [1];
            ref part referenceField : FieldSourceApi [0..1];
            port fieldIn : ~FieldPort;
        }
        part def NativeFieldMetrics :> FieldMetrics {
            doc /* Native type Optics::NativeFieldMetrics; src/glue/models/optics/FieldMetrics.hpp:36. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute metricWidth_m : Real {
                doc /* Native input metricWidth_m -> a_metricWidth_m (double). Exact registration/description and unit family: RegisterInput(&a_metricWidth_m,InputOptions("metricWidth_m").Optional().Description( "Fixed rectangular measurement width in metres; both dimensions zero selects the whole grid.")) */
            }
            attribute metricHeight_m : Real {
                doc /* Native input metricHeight_m -> a_metricHeight_m (double). Exact registration/description and unit family: RegisterInput(&a_metricHeight_m,InputOptions("metricHeight_m").Optional()) */
            }
            attribute metricCenterX_m : Real {
                doc /* Native input metricCenterX_m -> a_metricCenterX_m (double). Exact registration/description and unit family: RegisterInput(&a_metricCenterX_m,InputOptions("metricCenterX_m").Optional()) */
            }
            attribute metricCenterY_m : Real {
                doc /* Native input metricCenterY_m -> a_metricCenterY_m (double). Exact registration/description and unit family: RegisterInput(&a_metricCenterY_m,InputOptions("metricCenterY_m").Optional()) */
            }
        }
        part def FieldMetricsWriter :> GlueCore::OrderObject {
            doc /* Native type Optics::FieldMetricsWriter; src/glue/models/optics/FieldMetrics.hpp:50. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute filename : String {
                doc /* Native input filename -> a_filename (std::string). Exact registration/description and unit family: RegisterInput(&a_filename,InputOptions("filename").Required()) */
            }
            ref part metrics : FieldMetricSource [1];
            port metricsIn : ~MetricsPort;
        }
        abstract part def PowerMeter :> PowerMeterApi, GlueCore::OrderObject {
            doc /* Native type Optics::PowerMeter; src/glue/models/optics/PowerMeter.hpp:11. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute observed_generation : Integer;
            attribute observed_power_W : Real;
            attribute observed_incidentPower_W : Real;
            attribute observed_capturedFraction : Real;
            ref part inputField : FieldSourceApi [1];
            port fieldIn : ~FieldPort;
            action GetPowerReading {
                doc /* Native C++ signature: virtual std::shared_ptr<const PowerReading> GetPowerReading() const = 0; source src/glue/models/api/optics/PowerMeter.hpp. This is a non-executable API signature, not a SysML physics implementation. */
                out item result : ApiValue;
            }
        }
        part def IdealPowerMeter :> PowerMeter {
            doc /* Native type Optics::IdealPowerMeter; src/glue/models/optics/PowerMeter.hpp:32. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute apertureDiameter_m : Real {
                doc /* Native input apertureDiameter_m -> a_apertureDiameter_m (double). Exact registration/description and unit family: RegisterInput(&a_apertureDiameter_m,InputOptions("apertureDiameter_m").Optional() .Description("Fixed circular collection diameter in metres; zero collects the whole represented plane.")) */
            }
            attribute centerX_m : Real {
                doc /* Native input centerX_m -> a_centerX_m (double). Exact registration/description and unit family: RegisterInput(&a_centerX_m,InputOptions("centerX_m").Optional()) */
            }
            attribute centerY_m : Real {
                doc /* Native input centerY_m -> a_centerY_m (double). Exact registration/description and unit family: RegisterInput(&a_centerY_m,InputOptions("centerY_m").Optional()) */
            }
        }
        part def SHMeasurementAudit :> MeasurementAuditSource, GlueCore::OrderObject {
            doc /* Native type Optics::SHMeasurementAudit; src/glue/models/optics/ExposureAudit.hpp:14. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            ref part sensor : SlopeSensor [1];
            ref part camera : CameraModelApi [1];
        }
        part def WavefrontExposureAudit :> WavefrontAuditSource, GlueCore::OrderObject {
            doc /* Native type Optics::WavefrontExposureAudit; src/glue/models/optics/ExposureAudit.hpp:28. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute truthPlane : String {
                doc /* Native input truthPlane -> a_truthPlane (std::string). Exact registration/description and unit family: RegisterInput(&a_truthPlane,InputOptions("truthPlane").Required()) */
            }
            attribute nominalPlane : String {
                doc /* Native input nominalPlane -> a_nominalPlane (std::string). Exact registration/description and unit family: RegisterInput(&a_nominalPlane,InputOptions("nominalPlane").Required()) */
            }
            attribute nominalIdentity : String {
                doc /* Native input nominalIdentity -> a_nominalIdentity (std::string). Exact registration/description and unit family: RegisterInput(&a_nominalIdentity,InputOptions("nominalIdentity").Description("Declared configuration identity of the frozen nominal branch; include it in run provenance.").Required()) */
            }
            attribute measurementPlane : String {
                doc /* Native input measurementPlane -> a_measurementPlane (std::string). Exact registration/description and unit family: RegisterInput(&a_measurementPlane,InputOptions("measurementPlane").Required()) */
            }
            attribute pupilDiameter_m : Real {
                doc /* Native input pupilDiameter_m -> a_pupilDiameter_m (double). Exact registration/description and unit family: RegisterInput(&a_pupilDiameter_m,InputOptions("pupilDiameter_m").Optional()) */
            }
            attribute centerX_m : Real {
                doc /* Native input centerX_m -> a_centerX_m (double). Exact registration/description and unit family: RegisterInput(&a_centerX_m,InputOptions("centerX_m").Optional()) */
            }
            attribute centerY_m : Real {
                doc /* Native input centerY_m -> a_centerY_m (double). Exact registration/description and unit family: RegisterInput(&a_centerY_m,InputOptions("centerY_m").Optional()) */
            }
            attribute fixedWeights : Real [*] ordered {
                doc /* Native input fixedWeights -> a_weights (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_weights,InputOptions("fixedWeights").Description("Optional row-major nonnegative fixed weights; otherwise use the declared circular pupil.").Optional()) */
            }
            attribute referenceCoefficients_m : Real [*] ordered {
                doc /* Native input referenceCoefficients_m -> a_referenceCoefficients_m (std::vector<double>). Exact registration/description and unit family: RegisterInput(&a_referenceCoefficients_m,InputOptions("referenceCoefficients_m").Description("Calibrated nominal estimate in this basis; subtract before comparison to the frozen nominal field. Empty declares zero.").Optional()) */
            }
            attribute minimumRelativeIntensity : Real {
                doc /* Native input minimumRelativeIntensity -> a_minimumRelativeIntensity (double). Exact registration/description and unit family: RegisterInput(&a_minimumRelativeIntensity,InputOptions("minimumRelativeIntensity").Optional()) */
            }
            attribute minimumCircularResultant : Real {
                doc /* Native input minimumCircularResultant -> a_minimumCircularResultant (double). Exact registration/description and unit family: RegisterInput(&a_minimumCircularResultant,InputOptions("minimumCircularResultant").Optional()) */
            }
            attribute maximumRelativePhase_rad : Real {
                doc /* Native input maximumRelativePhase_rad -> a_maximumPhase_rad (double). Exact registration/description and unit family: RegisterInput(&a_maximumPhase_rad,InputOptions("maximumRelativePhase_rad").Description("Validity gate for the selected relative phase branch; does not certify unique unwrapping.").Optional()) */
            }
            attribute pendingCapacity : Integer {
                doc /* Native input pendingCapacity -> a_pendingCapacity (std::size_t). Exact registration/description and unit family: RegisterInput(&a_pendingCapacity,InputOptions("pendingCapacity").Description("Bound on completed compact truth records awaiting delayed estimates.").Optional()) */
            }
            ref part truthField : FieldSourceApi [1];
            ref part nominalField : FieldSourceApi [1];
            ref part camera : CameraModelApi [1];
            ref part reconstructor : PhaseReconstructorApi [1];
            ref part sensor : WavefrontSensorApi [1];
            ref part basis : WavefrontBasisApi [1];
        }
        part def ExposureAuditWriter :> GlueCore::OrderObject {
            doc /* Native type Optics::ExposureAuditWriter; src/glue/models/optics/ExposureAudit.hpp:80. Input names are the registered Glue aliases; their member/source mappings are in contracts/native-header-contracts-v1.json. Numeric suffixes or documentation define units; no unvalidated parameter values are assigned here. */
            attribute filename : String {
                doc /* Native input filename -> a_filename (std::string). Exact registration/description and unit family: RegisterInput(&a_filename,InputOptions("filename").Required()) */
            }
            ref part measurementAudit : MeasurementAuditSource [0..1];
            ref part wavefrontAudit : WavefrontAuditSource [0..1];
        }
        part def FftSolverFftw :> FftSolver, GlueCore::Object {
            doc /* Native backend-specific FFT implementation; the experiment can select either implementation without changing the optical component contracts. */
        }
        part def PinnedNominalFieldSource :> FieldSource {
            doc /* Native type Optics::PinnedNominalFieldSource; src/glue/models/optics/PinnedNominalFieldSource.hpp. Reads one immutable same-plane reference from the checksum-pinned layout package and retains native CPU/GPU storage. Initialization validates grid, wavelength, exact payload size and finite complex samples; Update does not reload or evolve the field. */
            attribute filename : String {
                doc /* Required registered native input. GLUE_COMPLEX32_LE_V1 contains the grid and wavelength header followed by row-major interleaved little-endian complex float32 samples. No normalization or resampling is performed. */
            }
            ref part fftSolver : FftSolver [1];
            ref part nominalData : Parts::Part [0..1] {
                doc /* Configuration-level association to a resource owned and typed by the consuming study.
                    The native filename input selects the field file; nominalData is not an additional native
                    Glue reference. The reusable component catalog does not depend on a particular study. */
            }
        }
        part def CalibratedImageReconstructor :> glueoptics::Optics::PhaseReconstructor {
            doc /* Native Optics::CalibratedImageReconstructor; src/glue/models/optics/CalibratedImageReconstructor.hpp.
                Fast fixed linear mapping from actual WFS camera pixels to wavefront coefficients, without an
                iterative solve or centroid compression. Can offer lower measurement error within its calibrated
                operating range. Large phase or illumination changes can invalidate the linear approximation;
                calibration compatibility alone does not establish accuracy. Does not read simulator phase truth. */
            attribute calibrationFile : String {
                doc /* Native input calibrationFile; Immutable version1 XML manifest plus its little-endian float64 image-operator payload.. Native type string. */
            }
            attribute referencePlane : String {
                doc /* Native input referencePlane; referencePlane (Optional). Native type string. */
            }
            attribute calibration : String {
                doc /* Native input calibration; Expected WFS measurement calibration identity, distinct from the image reconstruction operator.. Native type string. */
            }
            attribute nominalIdentity : String {
                doc /* Native input nominalIdentity; Pinned nominal image/optical reference identity from the calibration bundle; not an online truth observation.. Native type string. */
            }
            attribute contentIdentity : String {
                doc /* Native input contentIdentity; Expected cir-v1:fnv1a64 content identity covering semantic metadata, pixel indices and exact payload bytes.. Native type string. */
            }
            attribute processingLatency_s : Real [0..1] {
                doc /* Native input processingLatency_s; processingLatency_s (Optional). Native type double. */
            }
            attribute maxPending : Integer [0..1] {
                doc /* Native input maxPending; maxPending (Optional). Native type unsigned long. */
            }
            ref part basis : glueoptics::OpticsApi::WavefrontBasisApi [1] {
                doc /* Native reference basis; basis. */
            }
            ref part sensor : glueoptics::OpticsApi::WavefrontSensorApi [1] {
                doc /* Native reference sensor; sensor. */
            }
        }
        part def CoherentImageReconstructor :> glueoptics::Optics::PhaseReconstructor {
            doc /* Native Optics::CoherentImageReconstructor; src/glue/models/optics/CoherentImageReconstructor.hpp.
                Experimental iterative fit of a coherent optical model to actual camera pixels. Fits amplitude
                and phase together, retaining image information discarded by slope-based reconstruction and
                allowing nonlinear departures from a fixed linear calibration. FFT/backend references preserve
                native device residency. A good detector-image fit does not prove correct phase recovery:
                noisy data, regularization bias, local minima and phase ambiguity remain unresolved limitations.
                Solves can be expensive or fail to converge. Requires further development and independent noisy,
                dynamic and closed-loop validation before general use; not a validated replacement for the
                study's reconstruction path. */
            attribute calibrationFile : String {
                doc /* Native input calibrationFile; Immutable coherent-image version1 manifest, recorded nominal field and numerical payload.. Native type string. */
            }
            attribute referencePlane : String {
                doc /* Native input referencePlane; referencePlane (Optional). Native type string. */
            }
            attribute calibration : String {
                doc /* Native input calibration; Expected WFS measurement calibration identity, separate from reconstruction identity.. Native type string. */
            }
            attribute nominalIdentity : String {
                doc /* Native input nominalIdentity; nominalIdentity (Optional). Native type string. */
            }
            attribute contentIdentity : String {
                doc /* Native input contentIdentity; Pinned coherent-image-v1:fnv1a64 semantic/calibration content identity.. Native type string. */
            }
            attribute processingLatency_s : Real [0..1] {
                doc /* Native input processingLatency_s; processingLatency_s (Optional). Native type double. */
            }
            attribute maxPending : Integer [0..1] {
                doc /* Native input maxPending; maxPending (Optional). Native type unsigned long. */
            }
            ref part basis : glueoptics::OpticsApi::WavefrontBasisApi [1] {
                doc /* Native reference basis; basis. */
            }
            ref part fftSolver : glueoptics::OpticsApi::FftSolver [1] {
                doc /* Native reference fftSolver; fftSolver. */
            }
            ref part sensor : glueoptics::OpticsApi::WavefrontSensorApi [1] {
                doc /* Native reference sensor; sensor. */
            }
        }
        part def ProjectedPhaseReconstructor :> glueoptics::Optics::PhaseReconstructor {
            doc /* Native Optics::ProjectedPhaseReconstructor; src/glue/models/optics/ProjectedPhaseReconstructor.hpp.
                Fixed linear adapter between calibrated wavefront bases, allowing sensor estimation and DM
                control to use different mode sets. Preserves upstream timing and validity. Performs no new
                measurement fit, recovers no omitted information and cannot correct upstream estimation error. */
            attribute sourceBasisIdentity : String {
                doc /* Native input sourceBasisIdentity; sourceBasisIdentity (Optional). Native type string. */
            }
            attribute projection : Real [*] ordered {
                doc /* Native input projection; Fixed row-major output modes by input modes OPD coefficient map; no coefficient truncation is implied.. Native type std::vector<double, std::allocator<double> >. */
            }
            attribute projectionIdentity : String {
                doc /* Native input projectionIdentity; Owned calibration identity pinning source/output bases and exact applied projection values.. Native type string. */
            }
            ref part basis : glueoptics::OpticsApi::WavefrontBasisApi [1] {
                doc /* Native reference basis; basis. */
            }
            ref part inputReconstructor : glueoptics::OpticsApi::PhaseReconstructorApi [1] {
                doc /* Native reference inputReconstructor; inputReconstructor. */
            }
        }
        part def CalibrationResponseWriter :> GlueCore::OrderObject {
            doc /* Native Optics::CalibrationResponseWriter; src/glue/models/optics/CalibrationResponseWriter.hpp. Calibration-only observer of a completed optical exposure and its actual detector. Writes continuous expected-response data; cannot satisfy a sensor measurement reference. */
            attribute filename : String {
                doc /* Native input filename; Calibration-only little-endian float64 expected native ADC response, with geometry JSON and domain/provenance CSV. Not camera frames.. Native type string. */
            }
            attribute maximumAllowedMeanBiasAdu : Real [0..1] {
                doc /* Native input maximumAllowedMeanBiasAdu; Maximum detector-supplied clipping/quantization mean-bias bound in ADU; invalid response envelopes stop calibration recording. (Optional). Native type double. */
            }
            ref part detectorCore : glueoptics::OpticsApi::DetectorCoreApi [1] {
                doc /* Native reference detectorCore; detectorCore. */
            }
            ref part exposure : glueoptics::OpticsApi::OpticalExposureSource [1] {
                doc /* Native reference exposure; exposure. */
            }
        }
        part def PhaseScreenWriter :> GlueCore::OrderObject {
            doc /* Native Optics::PhaseScreenWriter; src/glue/models/optics/PhaseScreenWriter.hpp. Diagnostic observer of a same-pitch crop from a scheduled raw phase realization. Does not advect or alter the turbulence. */
            attribute filename : String {
                doc /* Native input filename; Raw unwrapped phase ROI in radians, with native plane header and CSV metadata.. Native type string. */
            }
            attribute firstColumn : Integer [0..1] {
                doc /* Native input firstColumn; firstColumn (Optional). Native type unsigned long. */
            }
            attribute firstRow : Integer [0..1] {
                doc /* Native input firstRow; firstRow (Optional). Native type unsigned long. */
            }
            attribute outputColumns : Integer {
                doc /* Native input outputColumns; outputColumns (Optional). Native type unsigned long. */
            }
            attribute outputRows : Integer {
                doc /* Native input outputRows; outputRows (Optional). Native type unsigned long. */
            }
            ref part realization : glueoptics::OpticsApi::PhaseRealization [1] {
                doc /* Native reference realization; Raw explicit-domain phase realization, scheduled before this observer.. */
            }
        }
        part def RecordedFieldSequence :> glueoptics::Optics::FieldSource {
            doc /* Native Optics::RecordedFieldSequence; src/glue/models/optics/RecordedFieldSequence.hpp. Prescribed same-plane complex-field recordings held until explicit event times. No temporal interpolation or propagation; only the current payload is resident. */
            attribute filenames : String [*] ordered {
                doc /* Native input filenames; Ordered GLUE_COMPLEX32_LE_V1 complex recordings with exactly equal grids and wavelength. Only the current payload is loaded.. Native type std::vector<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >, std::allocator<std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > > >. */
            }
            attribute times_s : Real [*] ordered {
                doc /* Native input times_s; Strictly increasing finite event times in elapsed simulation seconds. Zero-order hold; first event must cover simulation start. Crossing multiple events in one update is an error.. Native type std::vector<double, std::allocator<double> >. */
            }
            ref part fftSolver : glueoptics::OpticsApi::FftSolver [1] {
                doc /* Native reference fftSolver; fftSolver. */
            }
        }
    }
    package OpticsCuda {
        private import glueoptics::OpticsApi::*;
        private import glueoptics::Optics::*;
        part def FftSolverCufft :> FftSolver, GlueCore::Object {
            doc /* Native backend-specific FFT implementation; the experiment can select either implementation without changing the optical component contracts. */
        }
    }
    package glue_optics_wave_bridge {
        package objects {
            private import glueoptics::OpticsApi::*;
            private import glueoptics::Optics::*;
            private import glueoptics::glue_optics_wave_bridge::api::*;
            part def DeformableMirrorElement :> glueoptics::glue_optics::objects::PlacedElementBase, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::integrations::wave::objects::DeformableMirrorElement; src/glue/optics/integrations/wave/objects/DeformableMirrorElement.hpp. One placed physical mirror aperture referencing the existing MirrorSurface coefficient/dynamics owner and one complex SpectralResponse coating. Ray geometry intersects finite sag; all numerical passes read the same immutable applied surface without advancing the plant. Positive height is optic-local +Z. */
                attribute radius : Real[0..1] {
                    doc /* Native input radius; Finite circular aperture in the same local frame as the surface basis. (Optional) IO units m. No value is assigned by this catalog. */
                }
                ref part surface : glueoptics::OpticsApi::MirrorSurfaceApi[1];
                ref part coating : glueoptics::OpticsApi::SpectralResponse[0..1];
                derived attribute responseFaceIndices : Integer[0..*] ordered redefines glueoptics::glue_optics::objects::PlacedElementBase::responseFaceIndices {
                    doc /* Power-only per-face overrides are unsupported here. Use the one complex coating resource; explicit instance assignments reject. */
                }
                derived ref part responses : glueoptics::glue_optics::api::OpticalResponseProviderApi[0..*] ordered redefines glueoptics::glue_optics::objects::PlacedElementBase::responses {
                    doc /* The physical DM reads its complex coating. This inherited override collection is not an exported reference. */
                }
            }
            part def GaussianWaveEmission :> glueoptics::Optics::FieldSource {
                doc /* Native glue::optics::integrations::wave::objects::GaussianWaveEmission; src/glue/optics/integrations/wave/objects/GaussianWaveEmission.hpp. Resident sampled-field reader of GaussianEmitter. Owns numerical grid/backend only; source and evaluation-root axes must be parallel, with arbitrary co-moving world pose supported. Wavelength is read from the source publication. First publication setup and stable resident update are qualified separately. */
                attribute gridColumns : Integer[1] {
                    doc /* Native input gridColumns; Numerical field columns. IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute gridRows : Integer[1] {
                    doc /* Native input gridRows; Numerical field rows. IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute gridColumnLength : Real[1] {
                    doc /* Native input gridColumnLength; Numerical column pitch. IO units m. No value is assigned by this catalog. */
                }
                attribute gridRowLength : Real[1] {
                    doc /* Native input gridRowLength; Numerical row pitch. IO units m. No value is assigned by this catalog. */
                }
                attribute originColumn : Real[0..1] {
                    doc /* Native input originColumn; Column index of evaluation-root x=0; negative selects the numerical grid center. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute originRow : Real[0..1] {
                    doc /* Native input originRow; Row index of evaluation-root y=0; negative selects the numerical grid center. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                ref part emitter : glueoptics::glue_optics::api::GaussianEmissionSourceApi[1];
                ref part rootFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                ref part fftSolver : glueoptics::OpticsApi::FftSolver[1];
                derived attribute observed_sampledPower : Real { doc /* Registered native output sampledPower. */ }
                derived attribute observed_emissionPlaneZ : Real { doc /* Registered native output emissionPlaneZ. */ }
                derived attribute observed_sourceGeneration : Integer { doc /* Registered native output sourceGeneration. */ }
                derived attribute observed_operatorChanges : Integer { doc /* Registered native output operatorChanges. */ }
                action Initialize {
                    doc /* Native void Initialize() override. Declaration only; native Glue owns behavior. */
                }
                action Update {
                    doc /* Native void Update() override. Declaration only; native Glue owns behavior. */
                }
            }
            part def DetectorGeometryCore :> glueoptics::Optics::DetectorCore, glueoptics::glue_optics::api::DetectorGeometrySourceApi {
                doc /* Native glue::optics::integrations::wave::objects::DetectorGeometryCore; src/glue/optics/integrations/wave/objects/DetectorGeometryCore.hpp. Existing DetectorCore electronics/noise bound to one DetectorGeometry owner. GetPixelPitch_m returns physical X pitch; full publication retains rectangular Y pitch. Inherited pixelPitch_m is a derived observation, not a native configuration input. */
                ref part geometry : glueoptics::glue_optics::api::DetectorGeometrySourceApi[1];
                derived attribute pixelPitch_m : Real redefines glueoptics::Optics::DetectorCore::pixelPitch_m {
                    doc /* Native geometry is read from the physical owner. This inherited feature is not a native input; explicit instance assignments reject. */
                }
                action Initialize {
                    doc /* Native void Initialize() override. Declaration only; native Glue owns behavior. */
                }
            }
            part def DetectorGeometryCamera :> glueoptics::Optics::SpectralPhysicalCamera {
                doc /* Native glue::optics::integrations::wave::objects::DetectorGeometryCamera; src/glue/optics/integrations/wave/objects/DetectorGeometryCamera.hpp. One SpectralPhysicalCamera acquisition using DetectorGeometryCore geometry. Incoming fields must be propagated to the coplanar aligned fieldFrame. Shared CameraFrame feeds preview/WFS without repeated exposure or noise. Physical signal mode is required; unsupported relative rotation or moving pixel geometry rejects. */
                ref part fieldFrame : glueoptics::glue_optics::api::SpatialStateProviderApi[1];
                derived attribute fpaColumns : Integer redefines glueoptics::Optics::PhysicalCamera::fpaColumns {
                    doc /* Native geometry is read from the physical owner. This inherited feature is not a native input; explicit instance assignments reject. */
                }
                derived attribute fpaRows : Integer redefines glueoptics::Optics::PhysicalCamera::fpaRows {
                    doc /* Native geometry is read from the physical owner. This inherited feature is not a native input; explicit instance assignments reject. */
                }
                derived attribute geometryMode : String redefines glueoptics::Optics::PhysicalCamera::geometryMode {
                    doc /* Native geometry is read from the physical owner. This inherited feature is not a native input; explicit instance assignments reject. */
                }
                derived attribute pixelPitchX : Real redefines glueoptics::Optics::PhysicalCamera::pixelPitchX {
                    doc /* Native geometry is read from the physical owner. This inherited feature is not a native input; explicit instance assignments reject. */
                }
                derived attribute pixelPitchY : Real redefines glueoptics::Optics::PhysicalCamera::pixelPitchY {
                    doc /* Native geometry is read from the physical owner. This inherited feature is not a native input; explicit instance assignments reject. */
                }
                derived attribute centerX : Real redefines glueoptics::Optics::PhysicalCamera::centerX {
                    doc /* Native geometry is read from the physical owner. This inherited feature is not a native input; explicit instance assignments reject. */
                }
                derived attribute centerY : Real redefines glueoptics::Optics::PhysicalCamera::centerY {
                    doc /* Native geometry is read from the physical owner. This inherited feature is not a native input; explicit instance assignments reject. */
                }
                action Initialize {
                    doc /* Native void Initialize() override. Declaration only; native Glue owns behavior. */
                }
            }
            part def DeformableMirrorReflection :> glueoptics::Optics::BeamPropagation {
                doc /* Native glue::optics::integrations::wave::objects::DeformableMirrorReflection; src/glue/optics/integrations/wave/objects/DeformableMirrorReflection.hpp. One resident scalar thin-sag reflection pass through a physical DeformableMirrorElement, optionally selected through ResolvedOpticElement. Signed OPD is 2*incident-local-Z*height. The reflected scalar output chart is explicitly left handed, not a proper SpatialState rotation. Declared angle/slope/remap bounds apply; not arbitrary surface diffraction. */
                attribute incidentDirection : Real[0..*] ordered {
                    doc /* Native input incidentDirection; Unit nominal input propagation direction in the resolved bench frame. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute inputXAxis : Real[0..*] ordered {
                    doc /* Native input inputXAxis; Unit input pixel X axis in the same frame, orthogonal to incidentDirection. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute footprintCenter : Real[0..*] ordered {
                    doc /* Native input footprintCenter; Input chief footprint on the nominal mirror plane in mirror-local coordinates. (Optional) IO units m. No value is assigned by this catalog. */
                }
                attribute inputConeHalfAngle : Real[0..1] {
                    doc /* Native input inputConeHalfAngle; Bound on the input angular spectrum about its nominal direction, at most 0.05 rad. (Optional) IO units rad. No value is assigned by this catalog. */
                }
                attribute maximumSurfaceSlope : Real[0..1] {
                    doc /* Native input maximumSurfaceSlope; Conservative applied slope bound for the thin-sag wave approximation; at most 0.05. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute maximumPupilRemapFraction : Real[0..1] {
                    doc /* Native input maximumPupilRemapFraction; Bound on unmodeled finite-sag footprint displacement/radius; at most 0.05. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                ref part mirror : glueoptics::glue_optics::api::OpticElementApi[1];
                derived attribute observed_operatorChanges : Integer { doc /* Registered native output operatorChanges. */ }
                derived attribute observed_surfaceGeneration : Integer { doc /* Registered native output surfaceGeneration. */ }
                derived attribute observed_maximumPupilRemapFraction : Real { doc /* Registered native output maximumPupilRemapFraction. */ }
                derived attribute observed_signedSurfaceOpdFactor : Real { doc /* Registered native output signedSurfaceOpdFactor. */ }
                action GetFieldPorts {
                    doc /* Native const MirrorFieldPorts& GetFieldPorts() const. Declaration only; native Glue owns behavior. */
                    out item result : glueoptics::glue_optics_wave_bridge::api::MirrorFieldPorts;
                }
            }
            part def SpectralOpticalResponse :> GlueCore::Object, glueoptics::glue_optics::api::OpticalResponseProviderApi {
                doc /* Native glue::optics::integrations::wave::objects::SpectralOpticalResponse; src/glue/optics/integrations/wave/objects/SpectralOpticalResponse.hpp. Numerical reference adapter exposing one existing complex SpectralResponse to geometric placed optics. Owns no coating curves or phases. Ray powers use the same complex coefficients and physical front/back ports as wave readers. */
                attribute identity : String[0..1] {
                    doc /* Native input identity; Optional diagnostic identity; response samples remain owned by the referenced resource. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                ref part spectralResponse : glueoptics::OpticsApi::SpectralResponse[1];
            }
            part def LensWavePropagation :> glueoptics::Optics::BeamPropagation {
                doc /* Native glue::optics::integrations::wave::objects::LensWavePropagation; src/glue/optics/integrations/wave/objects/LensWavePropagation.hpp. Current-field scalar forward WPM through the referenced physical conic singlet volume. Reuses actual lens geometry/material/pose; no duplicate focal length or nominal field. Lossless aligned binary air/glass scope; no backreflection, coatings or vector polarization. Axial/grid/window convergence is required for each new prescription and field range. The qualified five-field fixture is not a universal optical error bound. */
                attribute maximumAxialStep : Real[0..1] {
                    doc /* Native input maximumAxialStep; Maximum geometry midpoint slice thickness; establish axial convergence for the intended lens and fields. (Optional) IO units m. No value is assigned by this catalog. */
                }
                attribute maximumAxialSteps : Integer[0..1] {
                    doc /* Native input maximumAxialSteps; Explicit upper bound on physical volume slices. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute maximumResourceBytes : Integer[0..1] {
                    doc /* Native input maximumResourceBytes; Maximum resident geometry/kernel/workspace bytes, excluding the evolving optical field. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute reverse : Boolean[0..1] {
                    doc /* Native input reverse; Traverse the shared physical singlet from rear to front. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                ref part lens : glueoptics::glue_optics::api::OpticElementApi[1];
                ref part fftSolver : glueoptics::OpticsApi::FftSolver[1];
                derived attribute observed_operatorChanges : Integer { doc /* Registered native output operatorChanges. */ }
                derived attribute observed_axialSteps : Integer { doc /* Registered native output axialSteps. */ }
                derived attribute observed_evaluatedSteps : Integer { doc /* Registered native output evaluatedSteps. */ }
                derived attribute observed_fftCallsPerApply : Integer { doc /* Registered native output fftCallsPerApply. */ }
                derived attribute observed_residentResourceBytes : Integer { doc /* Registered native output residentResourceBytes. */ }
            }
            part def LensPupilPropagation :> glueoptics::Optics::BeamPropagation {
                doc /* Native glue::optics::integrations::wave::objects::LensPupilPropagation; src/glue/optics/integrations/wave/objects/LensPupilPropagation.hpp. Explicitly approximate paraxial ray-OPD/principal-plane pupil pass through the same physical singlet. No independently adjustable focal length. Qualify its field range against LensWavePropagation; current declared fixture agreement permits global piston only, not an absolute coherent phase claim. */
                attribute nominalCurvature : Real[0..1] {
                    doc /* Native input nominalCurvature; Signed inverse-metre nominal spherical curvature at the entrance principal plane; zero is collimated. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute reverse : Boolean[0..1] {
                    doc /* Native input reverse; Traverse the same physical lens from rear to front; grids remain transverse X/Y. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute radialSamples : Integer[0..1] {
                    doc /* Native input radialSamples; Reference ray-pupil samples; 33 through 65537. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute maximumRaySlope : Real[0..1] {
                    doc /* Native input maximumRaySlope; Declared paraxial slope bound; at most 0.25. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                attribute maximumPupilRemapFraction : Real[0..1] {
                    doc /* Native input maximumPupilRemapFraction; Maximum pupil displacement divided by radius for the phase-only pupil approximation; at most 0.05. (Optional) IO units unitless/native syntax. No value is assigned by this catalog. */
                }
                ref part lens : glueoptics::glue_optics::api::OpticElementApi[1];
                ref part fftSolver : glueoptics::OpticsApi::FftSolver[1];
                derived attribute observed_operatorChanges : Integer { doc /* Registered native output operatorChanges. */ }
                derived attribute observed_appliedFocalLength : Real { doc /* Registered native output appliedFocalLength. */ }
                derived attribute observed_frontPrincipalOffset : Real { doc /* Registered native output frontPrincipalOffset. */ }
                derived attribute observed_rearPrincipalOffset : Real { doc /* Registered native output rearPrincipalOffset. */ }
                derived attribute observed_maximumResidualOpd : Real { doc /* Registered native output maximumResidualOpd. */ }
                derived attribute observed_maximumPupilRemapFraction : Real { doc /* Registered native output maximumPupilRemapFraction. */ }
            }
            part def ResolvedOpticElement :> GlueCore::Object, glueoptics::glue_optics::api::OpticElementApi {
                doc /* Native glue::optics::integrations::wave::objects::ResolvedOpticElement; src/glue/optics/integrations/wave/objects/ResolvedOpticElement.hpp. Read-only numerical selector for the original physicalOwner after an explicit composed Bench/Mount rebuild. Owns no prescription, pose or dynamics. Getters never rebuild the bench or advance a plant. Owner BuildElement is used only to obtain its native identity; physical state remains shared. */
                ref part bench : glueoptics::glue_optics::api::BenchApi[1];
                ref part physicalOwner : glueoptics::glue_optics::api::OpticElementApi[1];
            }
        }
        package api {
            private import glueoptics::OpticsApi::*;
            item def MirrorFieldPorts {
                doc /* Native input/output scalar charts in the resolved bench frame. Each chart has origin_m, axisX, axisY, direction and explicit handedness. A reflected left-handed chart must not be used as a SpatialState rigid-body rotation. */
                item input : glueoptics::OpticsApi::ApiValue;
                item output : glueoptics::OpticsApi::ApiValue;
            }
        }
    }
}
