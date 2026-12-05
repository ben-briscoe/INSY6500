cmake_minimum_required( VERSION 3.22 )

# This client can be built without configuring or compiling Glue Optics.
if( CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR )
    project( GlueCameo VERSION 0.1.0 LANGUAGES NONE )
    include( "${CMAKE_CURRENT_SOURCE_DIR}/cmake/Standalone.cmake" )
    return()
endif()

# Cameo is an external client of Core's configuration service. The normal
# product build needs no licensed Cameo installation or vendor SDK.
AppendToProjEnv( PYTHONPATH "${CMAKE_CURRENT_SOURCE_DIR}/python" )

option( GLUE_OPTICS_BUILD_CAMEO_PLUGIN "Compile the external Cameo Refresh1 configuration and campaign plugins" OFF )
set( GLUE_OPTICS_CAMEO_ROOT "" CACHE PATH "Cameo Refresh1 installation with matching SysML v2 SDK" )
find_package( Java 17 COMPONENTS Development QUIET )

AddTest( NAME GlueCameoContractAudit
    COMMAND ${Python3_EXECUTABLE} -m unittest discover
        -s "${CMAKE_CURRENT_SOURCE_DIR}/test" -p "test_*.py"
    WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
    LABELS python fast glue-optics cameo contracts
    )

# External source fingerprints use the selected public dependency headers,
# independently of neighboring developer checkouts.
set( _cameoPublicHeaderIncludes "" )
foreach( _cameoDependency IN ITEMS glue-models::Api glue::Core )
    if( TARGET ${_cameoDependency} )
        get_target_property( _cameoDependencyIncludes ${_cameoDependency} INTERFACE_INCLUDE_DIRECTORIES )
        foreach( _cameoInclude IN LISTS _cameoDependencyIncludes )
            if( IS_ABSOLUTE "${_cameoInclude}" )
                list( APPEND _cameoPublicHeaderIncludes "${_cameoInclude}" )
            endif()
        endforeach()
    endif()
endforeach()
list( REMOVE_DUPLICATES _cameoPublicHeaderIncludes )
list( JOIN _cameoPublicHeaderIncludes "|" _cameoPublicHeaderIncludesEnv )
set_property( TEST GlueCameoContractAudit APPEND PROPERTY ENVIRONMENT
    "GLUE_CAMEO_DEPENDENCY_INCLUDE_ROOTS=${_cameoPublicHeaderIncludesEnv}" )
if( glue_VERSION VERSION_GREATER_EQUAL "2026.11.1" AND TARGET glue-models::Api )
    get_filename_component( _catalogCorePrefix "${glue_DIR}/../../.." ABSOLUTE )
    set( _catalogCoreCli "${_catalogCorePrefix}/bin/glue-config" )
    if( WIN32 )
        string( APPEND _catalogCoreCli ".cmd" )
    endif()
    set_property( TEST GlueCameoContractAudit APPEND PROPERTY ENVIRONMENT
        "GLUE_CAMEO_MODELS_CONFIG_CLI=${_catalogCoreCli}"
        "GLUE_CAMEO_MODELS_LIBRARY_DIR=$<TARGET_FILE_DIR:glue-models::Api>" )
    if( TARGET Optics )
        set( _catalogCommand "${_catalogCoreCli}" )
        if( WIN32 )
            list( PREPEND _catalogCommand cmd.exe /d /c )
        endif()
        AddTest( NAME GlueCameoWaveCatalog
            COMMAND ${_catalogCommand} catalog
                --library-path "$<TARGET_FILE_DIR:Optics>" --load-library Optics
                --report "${CMAKE_CURRENT_BINARY_DIR}/wave-native-catalog.json"
            WORKING_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}"
            LABELS python cameo contracts native )
        set_tests_properties( GlueCameoWaveCatalog PROPERTIES
            FIXTURES_SETUP GlueCameoWaveCatalogSnapshot )
        set_tests_properties( GlueCameoContractAudit PROPERTIES
            FIXTURES_REQUIRED GlueCameoWaveCatalogSnapshot )
        set_property( TEST GlueCameoContractAudit APPEND PROPERTY ENVIRONMENT
            "GLUE_CAMEO_WFS_NATIVE_CATALOG=${CMAKE_CURRENT_BINARY_DIR}/wave-native-catalog.json" )
    endif()
endif()

if( Java_Development_FOUND )
    get_filename_component( _cameoJavac "${Java_JAVAC_EXECUTABLE}" REALPATH )
    get_filename_component( _cameoJavaBin "${_cameoJavac}" DIRECTORY )
    get_filename_component( _cameoJdk "${_cameoJavaBin}" DIRECTORY )
    AddTest( NAME GlueCameoSemanticMapping
        COMMAND ${Python3_EXECUTABLE} "${CMAKE_CURRENT_SOURCE_DIR}/java/build_plugin.py"
            --pure-tests --jdk "${_cameoJdk}"
            --output "${CMAKE_CURRENT_BINARY_DIR}/java-tests"
            --write-power-request "${CMAKE_CURRENT_BINARY_DIR}/resolved-power-request.json"
            --write-core-request "${CMAKE_CURRENT_BINARY_DIR}/resolved-core-request.json"
        WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
        LABELS java fast glue-optics cameo contracts
        )
    set_tests_properties( GlueCameoSemanticMapping PROPERTIES
                         FIXTURES_SETUP GlueCameoResolvedRequest )
    AddTest( NAME GlueCameoCampaignLaunch
        COMMAND ${Python3_EXECUTABLE} "${CMAKE_CURRENT_SOURCE_DIR}/../cameo_glue_bridge/java/build_plugin.py"
            --pure-tests --jdk "${_cameoJdk}"
            --output "${CMAKE_CURRENT_BINARY_DIR}/campaign-java-tests"
        WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
        LABELS java fast glue-optics cameo campaigns
        )
    if( glue_VERSION VERSION_GREATER_EQUAL "2026.11.1" )
        get_filename_component( _cameoCorePrefix "${glue_DIR}/../../.." ABSOLUTE )
        set( _cameoCoreCli "${_cameoCorePrefix}/bin/glue-config" )
        if( WIN32 )
            string( APPEND _cameoCoreCli ".cmd" )
        endif()
        AddTest( NAME GlueCameoNativeCoreBoundary
            COMMAND ${Python3_EXECUTABLE} "${CMAKE_CURRENT_SOURCE_DIR}/test/native_core_smoke.py"
                --request "${CMAKE_CURRENT_BINARY_DIR}/resolved-core-request.json"
                --configuration-cli "${_cameoCoreCli}"
                --output "${CMAKE_CURRENT_BINARY_DIR}/native-core-check"
            WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
            LABELS python regression cameo core-only native )
        set_tests_properties( GlueCameoNativeCoreBoundary PROPERTIES
                             FIXTURES_REQUIRED GlueCameoResolvedRequest )
    endif()
    if( glue_VERSION VERSION_GREATER_EQUAL "2026.11.1" AND TARGET glue-models::Power )
        get_filename_component( _cameoCorePrefix "${glue_DIR}/../../.." ABSOLUTE )
        set( _cameoConfigCli "${_cameoCorePrefix}/bin/glue-config" )
        if( WIN32 )
            string( APPEND _cameoConfigCli ".cmd" )
        endif()
        AddTest( NAME GlueCameoNativeBoundary
            COMMAND ${Python3_EXECUTABLE} "${CMAKE_CURRENT_SOURCE_DIR}/test/native_power_smoke.py"
                --request "${CMAKE_CURRENT_BINARY_DIR}/resolved-power-request.json"
                --configuration-cli "${_cameoConfigCli}"
                --power-library-dir "$<TARGET_FILE_DIR:glue-models::Power>"
                --output "${CMAKE_CURRENT_BINARY_DIR}/native-power-check"
            WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
            LABELS python regression glue-optics cameo native
            )
        set_tests_properties( GlueCameoNativeBoundary PROPERTIES
                             FIXTURES_REQUIRED GlueCameoResolvedRequest )
    endif()
    if( glue_VERSION VERSION_GREATER_EQUAL "2026.11.1"
            AND TARGET glue-models::Api AND TARGET glue::OpticsModels )
        AddTest( NAME GlueCameoModelsNativeBoundary
            COMMAND ${Python3_EXECUTABLE} "${CMAKE_CURRENT_SOURCE_DIR}/test/native_models_smoke.py"
                --configuration-cli "${_catalogCoreCli}"
                --library-path "$<TARGET_FILE_DIR:glue::OpticsModels>"
                --library-path "$<TARGET_FILE_DIR:glue-models::Api>"
                --output "${CMAKE_CURRENT_BINARY_DIR}/native-models-check" --jdk "${_cameoJdk}"
            WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
            LABELS python regression cameo native cross-library )
    endif()
endif()

if( GLUE_OPTICS_BUILD_CAMEO_PLUGIN )
    if( NOT Java_Development_FOUND OR NOT GLUE_OPTICS_CAMEO_ROOT )
        message( FATAL_ERROR "Cameo plugin compilation requires a JDK and GLUE_OPTICS_CAMEO_ROOT pointing to Refresh1 or later." )
    endif()
    file( GLOB_RECURSE _cameoJavaSources CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/java/src/*.java" )
    add_custom_target( glue_cameo_plugin ALL
        COMMAND ${Python3_EXECUTABLE} "${CMAKE_CURRENT_SOURCE_DIR}/java/build_plugin.py"
            --cameo-root "${GLUE_OPTICS_CAMEO_ROOT}" --jdk "${_cameoJdk}"
            --output "${CMAKE_CURRENT_BINARY_DIR}/plugin-build"
            --distribution-output "${CMAKE_CURRENT_BINARY_DIR}/plugin-distribution"
        DEPENDS ${_cameoJavaSources}
                "${CMAKE_CURRENT_SOURCE_DIR}/java/build_plugin.py"
        COMMENT "Building the external Glue configuration client against the supported Cameo SDK."
        VERBATIM
        )
    install( DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/plugin-distribution/"
             DESTINATION "${GLUE_OPTICS_TOOLS_INSTALL_DIR}/cameo_glue/plugin" )

    get_filename_component( _campaignJavaRoot "${CMAKE_CURRENT_SOURCE_DIR}/../cameo_glue_bridge/java" ABSOLUTE )
    file( GLOB_RECURSE _campaignJavaSources CONFIGURE_DEPENDS
          "${_campaignJavaRoot}/src/*.java" "${_campaignJavaRoot}/test/*.java" )
    add_custom_target( glue_cameo_campaign_plugin ALL
        COMMAND ${Python3_EXECUTABLE} "${_campaignJavaRoot}/build_plugin.py"
            --cameo-root "${GLUE_OPTICS_CAMEO_ROOT}" --jdk "${_cameoJdk}"
            --output "${CMAKE_CURRENT_BINARY_DIR}/campaign-plugin-build"
            --distribution-output "${CMAKE_CURRENT_BINARY_DIR}/campaign-plugin-distribution"
        DEPENDS ${_campaignJavaSources} "${_campaignJavaRoot}/build_plugin.py"
                "${_campaignJavaRoot}/plugin.xml"
        COMMENT "Building the external Glue campaign menu against the supported Cameo SDK."
        VERBATIM
        )
    add_dependencies( glue_cameo_plugin glue_cameo_campaign_plugin )
    install( DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/campaign-plugin-distribution/"
             DESTINATION "${GLUE_OPTICS_TOOLS_INSTALL_DIR}/cameo_glue_bridge/plugin" )
endif()

install( DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/"
         DESTINATION "${GLUE_OPTICS_TOOLS_INSTALL_DIR}/cameo_glue"
         PATTERN "CMakeLists.txt" EXCLUDE
         PATTERN "test" EXCLUDE
         PATTERN "__pycache__" EXCLUDE
         PATTERN "*.pyc" EXCLUDE
         PATTERN "build" EXCLUDE
         PATTERN "output" EXCLUDE
         PATTERN "PowerVerification.sysml" EXCLUDE
         PATTERN "glue-models-power-example.json" EXCLUDE
         )
