package gluemodels {
    doc /* Selected Glue Models component library used by Optics. Native inheritance is specialization; native references remain references. Only the declared component slice is represented. Saved Cameo update and live import remain separate checks. */
    private import ScalarValues::*;
    private import GlueCore::*;
    package Api {
        package sensor {
            abstract part def ModelsCameraApi {
                doc /* Native glue::models::api::sensor::Camera; ../models/src/glue/models/api/sensor/Camera.hpp. Raw API; no native factory instance. */
                action GetHeight { doc /* Native signature: virtual std::uint32_t GetHeight() const. Declaration only. */ }
                action GetWidth { doc /* Native signature: virtual std::uint32_t GetWidth() const. Declaration only. */ }
                action GetIfov { doc /* Native signature: virtual double GetIfov() const. Declaration only. */ }
                action SetIfov { doc /* Native signature: virtual bool SetIfov( double ifov ). Declaration only. */ }
                action GetFocalLength { doc /* Native signature: virtual double GetFocalLength() const. Declaration only. */ }
                action GetPixelPitch { doc /* Native signature: virtual double GetPixelPitch() const. Declaration only. */ }
                action GetFov { doc /* Native signature: virtual LinAlg::Vector2d GetFov() const. Declaration only. */ }
                action GetImageRotation { doc /* Native signature: virtual double GetImageRotation() const. Declaration only. */ }
                action SetImageRotation { doc /* Native signature: virtual bool SetImageRotation( double imageRotation ). Declaration only. */ }
                action GetBoresight { doc /* Native signature: virtual LinAlg::Vector2d GetBoresight() const. Declaration only. */ }
                action SetBoresight { doc /* Native signature: virtual bool SetBoresight( const LinAlg::Vector2d& boresight ). Declaration only. */ }
                action GetFrame { doc /* Native signature: virtual const std::vector<std::uint8_t>& GetFrame() const = 0. Declaration only. */ }
            }
            abstract part def ModelsTrackSensorApi {
                doc /* Native glue::models::api::sensor::TrackSensor; ../models/src/glue/models/api/sensor/TrackSensor.hpp. Raw API; no native factory instance. */
                action GetMeasuredTracksECEF { doc /* Native signature: virtual const ::glue::models::common::TrackList& GetMeasuredTracksECEF() const. Declaration only. */ }
                action GetMeasuredTracksAER { doc /* Native signature: virtual const ::glue::models::common::TrackList& GetMeasuredTracksAER() const. Declaration only. */ }
            }
        }
        package platform {
            abstract part def ModelsPlatformApi {
                doc /* Native glue::models::api::Platform; ../models/src/glue/models/api/platform/Platform.hpp. Raw API; no native factory instance. */
                action GetBodyFrameConv { doc /* Native signature: virtual ::glue::BodyFrame_e GetBodyFrameConv() const. Declaration only. */ }
                action GetRefLLA { doc /* Native signature: virtual LinAlg::Vector3d GetRefLLA() const. Declaration only. */ }
                action GetRefECEF { doc /* Native signature: virtual LinAlg::Vector3d GetRefECEF() const. Declaration only. */ }
                action GetPosECEF { doc /* Native signature: virtual LinAlg::Vector3d GetPosECEF() const. Declaration only. */ }
                action GetVelECEF { doc /* Native signature: virtual LinAlg::Vector3d GetVelECEF() const. Declaration only. */ }
                action GetAccECEF { doc /* Native signature: virtual LinAlg::Vector3d GetAccECEF() const. Declaration only. */ }
                action GetOriECEF { doc /* Native signature: virtual LinAlg::Vector3d GetOriECEF() const. Declaration only. */ }
                action GetAngularVelECEF { doc /* Native signature: virtual LinAlg::Vector3d GetAngularVelECEF() const. Declaration only. */ }
                action GetRotmBodyFromECEF { doc /* Native signature: virtual LinAlg::Matrix3d GetRotmBodyFromECEF( const ::glue::BodyFrame_e conv = ::glue::BodyFrame::RPY ). Declaration only. */ }
                action GetGeometryAsset { doc /* Native signature: virtual const ::glue::models::api::common::GeometryAsset& GetGeometryAsset() const. Declaration only. */ }
            }
        }
        package environment {
            abstract part def ModelsSceneInfoApi {
                doc /* Native glue::models::api::environment::SceneInfo; ../models/src/glue/models/api/environment/SceneInfo.hpp. Raw API; no native factory instance. */
                action GetHost { doc /* Native signature: virtual PlatformPtr GetHost() const. Declaration only. */ }
                action GetRelGeometries { doc /* Native signature: virtual const RelGeoMap& GetRelGeometries() const. Declaration only. */ }
            }
            abstract part def ModelsRelGeoApi {
                doc /* Native glue::models::api::environment::RelGeo; ../models/src/glue/models/api/environment/RelGeo.hpp. Raw API; no native factory instance. */
                action RelPosAER { doc /* Native signature: virtual LinAlg::Vector3d RelPosAER(). Declaration only. */ }
                action RelPosNED { doc /* Native signature: virtual LinAlg::Vector3d RelPosNED(). Declaration only. */ }
                action RelVelAER { doc /* Native signature: virtual LinAlg::Vector3d RelVelAER(). Declaration only. */ }
                action SecondaryPosECEF { doc /* Native signature: virtual LinAlg::Vector3d SecondaryPosECEF() const. Declaration only. */ }
                action SecondaryVelECEF { doc /* Native signature: virtual LinAlg::Vector3d SecondaryVelECEF() const. Declaration only. */ }
                action SecondaryInstanceName { doc /* Native signature: virtual std::string SecondaryInstanceName() const. Declaration only. */ }
                action GetSecondaryObj { doc /* Native signature: virtual ::glue::models::api::PlatformPtr GetSecondaryObj() const. Declaration only. */ }
            }
            abstract part def ModelsIrPropagationApi {
                doc /* Native glue::models::api::environment::IrPropagation; ../models/src/glue/models/api/environment/IrPropagation.hpp. Raw API; no native factory instance. */
            }
        }
        package vulnerability {
            abstract part def ModelsVulnerabilityApi {
                doc /* Native glue::models::api::Vulnerability; ../models/src/glue/models/api/vulnerability/Vulnerability.hpp. Raw API; no native factory instance. */
            }
        }
    }
    package Sensor {
        package camera {
            package effects {
                abstract part def ModelsSimpleIrFrameEffectApi {
                    doc /* Native glue::models::sensor::SimpleIrFrameEffect; ../models/src/glue/models/sensor/camera/effects/SimpleIrEffect.hpp. Raw API; no native factory instance. */
                    action ApplyFrameEffect { doc /* Native signature: virtual void ApplyFrameEffect( cv::Mat& image ) = 0. Declaration only. */ }
                }
                abstract part def ModelsSimpleIrObjectEffectApi {
                    doc /* Native glue::models::sensor::SimpleIrObjectEffect; ../models/src/glue/models/sensor/camera/effects/SimpleIrEffect.hpp. Raw API; no native factory instance. */
                    action ApplyObjectEffect { doc /* Native signature: virtual void ApplyObjectEffect( cv::Mat& objectImage , const LinAlg::Vector3d& relPosAER , const LinAlg::Vector2d& pixelCenter ) = 0. Declaration only. */ }
                }
                abstract part def ModelsSimpleIrCameraEffectApi {
                    doc /* Native glue::models::sensor::SimpleIrCameraEffect; ../models/src/glue/models/sensor/camera/effects/SimpleIrEffect.hpp. Raw API; no native factory instance. */
                    action GetExposureSampleCount { doc /* Native signature: virtual std::uint32_t GetExposureSampleCount( const SimpleIrExposureContext& context ) const = 0. Declaration only. */ }
                    action GetExposureSamplingPlan { doc /* Native signature: virtual SimpleIrExposureSamplingPlan GetExposureSamplingPlan( const SimpleIrExposureContext& context ) const. Declaration only. */ }
                    action UsesTemporalAccumulation { doc /* Native signature: virtual bool UsesTemporalAccumulation() const. Declaration only. */ }
                }
                part def Background :> GlueCore::Object {
                    doc /* Native glue::models::sensor::Background; ../models/src/glue/models/sensor/camera/effects/Background.hpp. Native library Sensor. Inputs and references match the selected native constructor. */
                    attribute enable : Boolean[0..1] {
                        doc /* Native input enable; bool; IO units native syntax. */
                    }
                    attribute imageFile : String[0..1] {
                        doc /* Native input imageFile; path; IO units native syntax. */
                    }
                    attribute metadataFile : String[0..1] {
                        doc /* Native input metadataFile; path; IO units native syntax. */
                    }
                    attribute intensityScale : Real[0..1] {
                        doc /* Native input intensityScale; double; IO units native syntax. */
                    }
                    attribute azimuthOffset : Real[0..1] {
                        doc /* Native input azimuthOffset; double; IO units rad. */
                    }
                    attribute elevationOffset : Real[0..1] {
                        doc /* Native input elevationOffset; double; IO units rad. */
                    }
                    action RegisterIO { doc /* Native signature: void RegisterIO() override. Declaration only. */ }
                }
            }
            part def SimpleIr :> gluemodels::Api::sensor::ModelsCameraApi, GlueCore::OrderObject {
                doc /* Native glue::models::sensor::SimpleIr; ../models/src/glue/models/sensor/camera/SimpleIr.hpp. Native library Sensor. Inputs and references match the selected native constructor. */
                attribute height : Integer[0..1] {
                    doc /* Native input height; unsigned int; IO units native syntax. */
                }
                attribute width : Integer[0..1] {
                    doc /* Native input width; unsigned int; IO units native syntax. */
                }
                attribute bitdepth : Integer[0..1] {
                    doc /* Native input bitdepth; unsigned int; IO units native syntax. */
                }
                attribute ifov : Real[0..1] {
                    doc /* Native input ifov; double; IO units rad. */
                }
                attribute imageRotation : Real[0..1] {
                    doc /* Native input imageRotation; double; IO units rad. */
                }
                attribute boresight : Real[0..*] ordered {
                    doc /* Native input boresight; LinAlg::Vector<double, 2ul>; IO units rad. */
                }
                attribute pixelPitch : Real[0..1] {
                    doc /* Native input pixelPitch; double; IO units m. */
                }
                attribute detectorMinIrradiance : Real[0..1] {
                    doc /* Native input detectorMinIrradiance; double; IO units native syntax. */
                }
                attribute detectorMaxIrradiance : Real[0..1] {
                    doc /* Native input detectorMaxIrradiance; double; IO units native syntax. */
                }
                attribute triangulationMinPixelRadius : Real[0..1] {
                    doc /* Native input triangulationMinPixelRadius; double; IO units native syntax. */
                }
                attribute triangulationSubsamplesPerAxis : Integer[0..1] {
                    doc /* Native input triangulationSubsamplesPerAxis; unsigned int; IO units native syntax. */
                }
                attribute integrationTime : Real[0..1] {
                    doc /* Native input integrationTime; double; IO units s. */
                }
                attribute sampleRate : Real[0..1] {
                    doc /* Native input sampleRate; double; IO units Hz. */
                }
                attribute videoSavefile : String[0..1] {
                    doc /* Native input videoSavefile; path; IO units native syntax. */
                }
                attribute frameSavePath : String[0..1] {
                    doc /* Native input frameSavePath; path; IO units native syntax. */
                }
                attribute frameSaveBitdepth : Integer[0..1] {
                    doc /* Native input frameSaveBitdepth; unsigned int; IO units native syntax. */
                }
                attribute framePngCompressionLevel : Integer[0..1] {
                    doc /* Native input framePngCompressionLevel; int; IO units native syntax. */
                }
                ref part background : gluemodels::Sensor::camera::effects::Background[0..1];
                ref part irPropagation : gluemodels::Api::environment::ModelsIrPropagationApi[0..1];
                ref part platform : gluemodels::Api::platform::ModelsPlatformApi[1];
                ref part sceneInfo : gluemodels::Api::environment::ModelsSceneInfoApi[1];
                ref part frameEffects : gluemodels::Sensor::camera::effects::ModelsSimpleIrFrameEffectApi[0..*] ordered;
                ref part objectEffects : gluemodels::Sensor::camera::effects::ModelsSimpleIrObjectEffectApi[0..*] ordered;
                ref part superSampleEffects : gluemodels::Sensor::camera::effects::ModelsSimpleIrCameraEffectApi[0..*] ordered;
                action GetHeight { doc /* Native signature: std::uint32_t GetHeight() const override. Declaration only. */ }
                action GetWidth { doc /* Native signature: std::uint32_t GetWidth() const override. Declaration only. */ }
                action GetIfov { doc /* Native signature: double GetIfov() const override. Declaration only. */ }
                action SetIfov { doc /* Native signature: bool SetIfov( double ifov ) override. Declaration only. */ }
                action GetFocalLength { doc /* Native signature: double GetFocalLength() const override. Declaration only. */ }
                action GetPixelPitch { doc /* Native signature: double GetPixelPitch() const override. Declaration only. */ }
                action GetFov { doc /* Native signature: LinAlg::Vector2d GetFov() const override. Declaration only. */ }
                action GetImageRotation { doc /* Native signature: double GetImageRotation() const override. Declaration only. */ }
                action SetImageRotation { doc /* Native signature: bool SetImageRotation( double imageRotation ) override. Declaration only. */ }
                action GetBoresight { doc /* Native signature: LinAlg::Vector2d GetBoresight() const override. Declaration only. */ }
                action SetBoresight { doc /* Native signature: bool SetBoresight( const LinAlg::Vector2d& boresight ) override. Declaration only. */ }
                action GetFrame { doc /* Native signature: const std::vector<std::uint8_t>& GetFrame() const override. Declaration only. */ }
                action RegisterReferences { doc /* Native signature: void RegisterReferences() override. Declaration only. */ }
                action Initialize { doc /* Native signature: void Initialize() override. Declaration only. */ }
                action Update { doc /* Native signature: void Update() override. Declaration only. */ }
            }
        }
        part def GeometricSensor :> gluemodels::Api::sensor::ModelsTrackSensorApi, GlueCore::OrderObject {
            doc /* Native glue::models::sensor::GeometricSensor; ../models/src/glue/models/sensor/GeometricSensor.hpp. Native library Sensor. Inputs and references match the selected native constructor. */
            attribute trkEstFrames : Integer[0..1] {
                doc /* Native input trkEstFrames; unsigned int; IO units native syntax. */
            }
            attribute enableTrackLogging : Boolean[0..1] {
                doc /* Native input enableTrackLogging; bool; IO units native syntax. */
            }
            attribute trackLoggingBinary : Boolean[0..1] {
                doc /* Native input trackLoggingBinary; bool; IO units native syntax. */
            }
            attribute trackFilename : String[0..1] {
                doc /* Native input trackFilename; string; IO units native syntax. */
            }
            ref part fovBounds : gluemodels::Common::FOVBounds[1];
            ref part noise : gluemodels::Sensor::MLRRNoiseAER[1];
            ref part sceneInfo : gluemodels::Api::environment::ModelsSceneInfoApi[1];
            action GetTruthTracksECEF { doc /* Native signature: const ::glue::models::common::TrackList& GetTruthTracksECEF() const. Declaration only. */ }
            action GetTruthTracksAER { doc /* Native signature: const ::glue::models::common::TrackList& GetTruthTracksAER() const. Declaration only. */ }
            action GetMeasuredTracksECEF { doc /* Native signature: const ::glue::models::common::TrackList& GetMeasuredTracksECEF() const override. Declaration only. */ }
            action GetMeasuredTracksAER { doc /* Native signature: const ::glue::models::common::TrackList& GetMeasuredTracksAER() const override. Declaration only. */ }
        }
        part def MLRRNoiseAER :> GlueCore::Object {
            doc /* Native glue::models::sensor::MLRRNoiseAER; ../models/src/glue/models/sensor/MLRRNoiseAER.hpp. Native library Sensor. Inputs and references match the selected native constructor. */
            attribute azMeanAbsBias : Real[0..1] {
                doc /* Native input azMeanAbsBias; double; IO units rad. */
            }
            attribute azBiasStdDev : Real[0..1] {
                doc /* Native input azBiasStdDev; double; IO units rad. */
            }
            attribute azStdDev : Real[0..1] {
                doc /* Native input azStdDev; double; IO units rad. */
            }
            attribute azLambda : Real[0..1] {
                doc /* Native input azLambda; double; IO units native syntax. */
            }
            attribute elMeanAbsBias : Real[0..1] {
                doc /* Native input elMeanAbsBias; double; IO units rad. */
            }
            attribute elBiasStdDev : Real[0..1] {
                doc /* Native input elBiasStdDev; double; IO units rad. */
            }
            attribute elLambda : Real[0..1] {
                doc /* Native input elLambda; double; IO units native syntax. */
            }
            attribute elStdDev : Real[0..1] {
                doc /* Native input elStdDev; double; IO units rad. */
            }
            attribute rngMeanAbsBias : Real[0..1] {
                doc /* Native input rngMeanAbsBias; double; IO units m. */
            }
            attribute rngBiasStdDev : Real[0..1] {
                doc /* Native input rngBiasStdDev; double; IO units m. */
            }
            attribute rngStdDev : Real[0..1] {
                doc /* Native input rngStdDev; double; IO units m. */
            }
            attribute rngLambda : Real[0..1] {
                doc /* Native input rngLambda; double; IO units native syntax. */
            }
            attribute azRateMeanAbsBias : Real[0..1] {
                doc /* Native input azRateMeanAbsBias; double; IO units rad. */
            }
            attribute azRateBiasStdDev : Real[0..1] {
                doc /* Native input azRateBiasStdDev; double; IO units rad. */
            }
            attribute azRateStdDev : Real[0..1] {
                doc /* Native input azRateStdDev; double; IO units rad. */
            }
            attribute azRateLambda : Real[0..1] {
                doc /* Native input azRateLambda; double; IO units native syntax. */
            }
            attribute elRateMeanAbsBias : Real[0..1] {
                doc /* Native input elRateMeanAbsBias; double; IO units rad. */
            }
            attribute elRateBiasStdDev : Real[0..1] {
                doc /* Native input elRateBiasStdDev; double; IO units rad. */
            }
            attribute elRateLambda : Real[0..1] {
                doc /* Native input elRateLambda; double; IO units native syntax. */
            }
            attribute elRateStdDev : Real[0..1] {
                doc /* Native input elRateStdDev; double; IO units rad. */
            }
            attribute rngRateMeanAbsBias : Real[0..1] {
                doc /* Native input rngRateMeanAbsBias; double; IO units m. */
            }
            attribute rngRateBiasStdDev : Real[0..1] {
                doc /* Native input rngRateBiasStdDev; double; IO units m. */
            }
            attribute rngRateStdDev : Real[0..1] {
                doc /* Native input rngRateStdDev; double; IO units m. */
            }
            attribute rngRateLambda : Real[0..1] {
                doc /* Native input rngRateLambda; double; IO units native syntax. */
            }
            attribute seed : Integer[0..1] {
                doc /* Native input seed; int; IO units native syntax. */
            }
            action RegisterIO { doc /* Native signature: void RegisterIO() override. Declaration only. */ }
        }
    }
    package Platform {
        part def Base :> gluemodels::Api::platform::ModelsPlatformApi, GlueCore::OrderObject {
            doc /* Native glue::models::platform::Base; ../models/src/glue/models/platform/Base.hpp. Native library Platform. Inputs and references match the selected native constructor. */
            attribute refLLA : String[0..1] {
                doc /* Native input refLLA; glue::Utils::GeoVec<double>; IO units native syntax. Opaque native value syntax is parsed by Core. */
            }
            attribute bodyFrmCnv : String[0..1] {
                doc /* Native input bodyFrmCnv; glue::BodyFrame::e; IO units native syntax. */
            }
            attribute timeECIRef : String[0..1] {
                doc /* Native input timeECIRef; string; IO units native syntax. */
            }
            attribute friendly : Boolean[0..1] {
                doc /* Native input friendly; bool; IO units native syntax. */
            }
            attribute irReflectance : Real[0..1] {
                doc /* Native input irReflectance; double; IO units native syntax. */
            }
            attribute internalIrradiance : Real[0..1] {
                doc /* Native input internalIrradiance; double; IO units native syntax. */
            }
            attribute earthModel : String[0..1] {
                doc /* Native input earthModel; glue::EarthModel::e; IO units native syntax. */
            }
            attribute 'geometry.file' : String[0..1] {
                doc /* Native input geometry.file; path; IO units native syntax. */
            }
            attribute 'geometry.scale' : Real[0..1] {
                doc /* Native input geometry.scale; double; IO units native syntax. */
            }
            attribute 'geometry.rotation' : Real[0..*] ordered {
                doc /* Native input geometry.rotation; LinAlg::Vector<double, 3ul>; IO units rad. */
            }
            attribute 'geometry.offset' : Real[0..*] ordered {
                doc /* Native input geometry.offset; LinAlg::Vector<double, 3ul>; IO units m. */
            }
            ref part vulnerability : gluemodels::Api::vulnerability::ModelsVulnerabilityApi[0..1];
            action GetPosECEF { doc /* Native signature: virtual LinAlg::Vector3d GetPosECEF() const override. Declaration only. */ }
            action GetVelECEF { doc /* Native signature: virtual LinAlg::Vector3d GetVelECEF() const override. Declaration only. */ }
            action GetOriECEF { doc /* Native signature: virtual LinAlg::Vector3d GetOriECEF() const override. Declaration only. */ }
            action GetRefLLA { doc /* Native signature: virtual LinAlg::Vector3d GetRefLLA() const override. Declaration only. */ }
            action GetRefECEF { doc /* Native signature: virtual LinAlg::Vector3d GetRefECEF() const override. Declaration only. */ }
            action GetGeometryAsset { doc /* Native signature: const ::glue::models::api::common::GeometryAsset& GetGeometryAsset() const override. Declaration only. */ }
        }
        part def Stationary :> gluemodels::Platform::Base {
            doc /* Native glue::models::platform::Stationary; ../models/src/glue/models/platform/Stationary.hpp. Native library Platform. Inputs and references match the selected native constructor. */
            attribute position : Real[0..*] ordered {
                doc /* Native input position; LinAlg::Vector<double, 3ul>; IO units m. */
            }
            attribute orientation : Real[0..*] ordered {
                doc /* Native input orientation; LinAlg::Vector<double, 3ul>; IO units rad. */
            }
            attribute 'frame' : String[0..1] {
                doc /* Native input frame; glue::Frame::e; IO units native syntax. */
            }
            action RegisterIO { doc /* Native signature: void RegisterIO() override. Declaration only. */ }
            action Initialize { doc /* Native signature: void Initialize() override. Declaration only. */ }
            action Update { doc /* Native signature: void Update() override. Declaration only. */ }
        }
        part def ConstantMotion :> gluemodels::Platform::Base {
            doc /* Native glue::models::platform::ConstantMotion; ../models/src/glue/models/platform/ConstantMotion.hpp. Native library Platform. Inputs and references match the selected native constructor. */
            attribute position : Real[0..*] ordered {
                doc /* Native input position; LinAlg::Vector<double, 3ul>; IO units m. */
            }
            attribute velocity : Real[0..*] ordered {
                doc /* Native input velocity; LinAlg::Vector<double, 3ul>; IO units m/s. */
            }
            attribute acceleration : Real[0..*] ordered {
                doc /* Native input acceleration; LinAlg::Vector<double, 3ul>; IO units m/s/s. */
            }
            attribute 'frame' : String[0..1] {
                doc /* Native input frame; glue::Frame::e; IO units native syntax. */
            }
            attribute dieOnImpact : Boolean[0..1] {
                doc /* Native input dieOnImpact; bool; IO units native syntax. */
            }
            action RegisterIO { doc /* Native signature: void RegisterIO() override. Declaration only. */ }
            action Initialize { doc /* Native signature: void Initialize() override. Declaration only. */ }
            action Update { doc /* Native signature: void Update() override. Declaration only. */ }
        }
        part def Relative :> gluemodels::Platform::Base {
            doc /* Native glue::models::platform::Relative; ../models/src/glue/models/platform/Relative.hpp. Native library Platform. Inputs and references match the selected native constructor. */
            attribute offset : Real[0..*] ordered {
                doc /* Native input offset; LinAlg::Vector<double, 3ul>; IO units native syntax. */
            }
            attribute 'frame' : String[0..1] {
                doc /* Native input frame; glue::Frame::e; IO units native syntax. */
            }
            attribute rotation : Real[0..*] ordered {
                doc /* Native input rotation; LinAlg::Vector<double, 3ul>; IO units rad. */
            }
            attribute orientationLocked : Boolean[0..1] {
                doc /* Native input orientationLocked; bool; IO units native syntax. */
            }
            ref part relObj : gluemodels::Platform::Base[1];
            action RegisterIO { doc /* Native signature: void RegisterIO() override. Declaration only. */ }
            action RegisterReferences { doc /* Native signature: void RegisterReferences() override. Declaration only. */ }
            action Initialize { doc /* Native signature: void Initialize() override. Declaration only. */ }
            action Update { doc /* Native signature: void Update() override. Declaration only. */ }
        }
        part def RelGeo :> GlueCore::OrderObject, gluemodels::Api::environment::ModelsRelGeoApi {
            doc /* Native glue::models::platform::RelGeo; ../models/src/glue/models/platform/RelGeo.hpp. Native library Platform. Inputs and references match the selected native constructor. */
            ref part primary : gluemodels::Platform::Base[1];
            ref part secondary : gluemodels::Platform::Base[1];
            action RelPosAER { doc /* Native signature: LinAlg::Vector3d RelPosAER() override. Declaration only. */ }
            action RelPosNED { doc /* Native signature: LinAlg::Vector3d RelPosNED() override. Declaration only. */ }
            action RelVelAER { doc /* Native signature: LinAlg::Vector3d RelVelAER() override. Declaration only. */ }
            action SecondaryPosECEF { doc /* Native signature: LinAlg::Vector3d SecondaryPosECEF() const override. Declaration only. */ }
            action SecondaryVelECEF { doc /* Native signature: LinAlg::Vector3d SecondaryVelECEF() const override. Declaration only. */ }
            action SecondaryInstanceName { doc /* Native signature: std::string SecondaryInstanceName() const override. Declaration only. */ }
            action GetSecondaryObj { doc /* Native signature: ::glue::models::api::PlatformPtr GetSecondaryObj() const override. Declaration only. */ }
        }
    }
    package Common {
        part def FOVBounds :> GlueCore::Object {
            doc /* Native glue::models::common::FOVBounds; ../models/src/glue/models/common/FOVBounds.hpp. Native library Platform. Inputs and references match the selected native constructor. */
            attribute minAz : Real[0..1] {
                doc /* Native input minAz; double; IO units rad. */
            }
            attribute maxAz : Real[0..1] {
                doc /* Native input maxAz; double; IO units rad. */
            }
            attribute minEl : Real[0..1] {
                doc /* Native input minEl; double; IO units rad. */
            }
            attribute maxEl : Real[0..1] {
                doc /* Native input maxEl; double; IO units rad. */
            }
            attribute minRange : Real[0..1] {
                doc /* Native input minRange; double; IO units m. */
            }
            attribute maxRange : Real[0..1] {
                doc /* Native input maxRange; double; IO units m. */
            }
            action RegisterIO { doc /* Native signature: void RegisterIO() override. Declaration only. */ }
        }
    }
    package Environment {
        part def SceneInfo :> GlueCore::OrderObject, gluemodels::Api::environment::ModelsSceneInfoApi {
            doc /* Native glue::models::environment::SceneInfo; ../models/src/glue/models/environment/SceneInfo.hpp. Native library Environment. Inputs and references match the selected native constructor. */
            attribute obscureFriendly : Boolean[0..1] {
                doc /* Native input obscureFriendly; bool; IO units native syntax. */
            }
            ref part host : gluemodels::Platform::Base[0..1];
            action GetHost { doc /* Native signature: ::glue::models::api::PlatformPtr GetHost() const override. Declaration only. */ }
            action GetRelGeometries { doc /* Native signature: const RelGeoMap_t& GetRelGeometries() const override. Declaration only. */ }
        }
    }
}
