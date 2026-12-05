# Generic external clients of Glue Core. Domain libraries and studies remain
# optional consumer assets; neither C++ headers nor native libraries are linked.
set( CMAKE_INSTALL_LIBDIR lib CACHE PATH "Unused native library directory for this Java/Python product" )
include( GNUInstallDirs )
include( CTest )
find_package( Python3 REQUIRED COMPONENTS Interpreter )
find_package( Java 17 QUIET COMPONENTS Development )

option( GLUE_CAMEO_BUILD_PLUGINS "Compile both Java plugins using the Cameo SDK" OFF )
set( GLUE_CAMEO_SDK_ROOT "" CACHE PATH "Cameo Refresh1 installation/SDK" )
set( GLUE_CAMEO_CORE_ROOT "" CACHE PATH "Installed Glue Core runtime" )
if( GLUE_CAMEO_CORE_ROOT )
    find_program( GLUE_CAMEO_CORE_CONFIG_CLI NAMES glue-config glue-config.cmd
                  PATHS "${GLUE_CAMEO_CORE_ROOT}/bin" NO_DEFAULT_PATH REQUIRED )
    get_filename_component( _selectedCoreBin "${GLUE_CAMEO_CORE_CONFIG_CLI}" DIRECTORY )
    get_filename_component( _selectedCoreBin "${_selectedCoreBin}" REALPATH )
    get_filename_component( _requestedCoreBin "${GLUE_CAMEO_CORE_ROOT}/bin" REALPATH )
    if( NOT _selectedCoreBin STREQUAL _requestedCoreBin )
        message( FATAL_ERROR "GLUE_CAMEO_CORE_CONFIG_CLI does not belong to the selected Core root. Clear that cached setting or select its matching runtime." )
    endif()
else()
    find_program( GLUE_CAMEO_CORE_CONFIG_CLI NAMES glue-config glue-config.cmd REQUIRED )
endif()
set( GLUE_CAMEO_DATA_DIR "${CMAKE_INSTALL_DATAROOTDIR}/glue-cameo" )
file( RELATIVE_PATH _clientDataFromBin "${CMAKE_INSTALL_FULL_BINDIR}"
                    "${CMAKE_INSTALL_FULL_DATAROOTDIR}/glue-cameo" )
string( REPLACE "/" "\\" _clientDataFromBinWindows "${_clientDataFromBin}" )
get_filename_component( _bridgeRoot "${CMAKE_CURRENT_SOURCE_DIR}/../cameo_glue_bridge" ABSOLUTE )

# Keep the source layout stable until the tooling's repository home is reviewed.
# Install only the framework catalog; downstream projects supply their own files.
install( DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/python/"
         DESTINATION "${GLUE_CAMEO_DATA_DIR}/cameo_glue/python"
         PATTERN "__pycache__" EXCLUDE PATTERN "*.pyc" EXCLUDE )
install( FILES "${CMAKE_CURRENT_SOURCE_DIR}/library/GlueCore.sysml"
         DESTINATION "${GLUE_CAMEO_DATA_DIR}/cameo_glue/library" )
install( FILES "${CMAKE_CURRENT_SOURCE_DIR}/bindings/glue-core.json"
               "${CMAKE_CURRENT_SOURCE_DIR}/bindings/glue-core-authored.json"
               "${CMAKE_CURRENT_SOURCE_DIR}/bindings/schema.json"
               "${CMAKE_CURRENT_SOURCE_DIR}/bindings/authored-types-schema.json"
         DESTINATION "${GLUE_CAMEO_DATA_DIR}/cameo_glue/bindings" )
install( FILES "${CMAKE_CURRENT_SOURCE_DIR}/check_installed.py"
         DESTINATION "${GLUE_CAMEO_DATA_DIR}/cameo_glue" )
install( DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/java/"
         DESTINATION "${GLUE_CAMEO_DATA_DIR}/cameo_glue/java"
         PATTERN "build" EXCLUDE PATTERN "output" EXCLUDE
         PATTERN "__pycache__" EXCLUDE PATTERN "*.pyc" EXCLUDE )
install( DIRECTORY "${_bridgeRoot}/cameo_glue_bridge"
         DESTINATION "${GLUE_CAMEO_DATA_DIR}/cameo_glue_bridge"
         PATTERN "__pycache__" EXCLUDE PATTERN "*.pyc" EXCLUDE
         PATTERN "compiler.py" EXCLUDE PATTERN "model_export.py" EXCLUDE
         PATTERN "sampling.py" EXCLUDE )

# Wrappers reference their installed location rather than this checkout. Python
# is a selected external runtime; the two packages otherwise use the stdlib.
set( _runtimeCommands glue-campaign glue-cameo-audit glue-cameo-python )
foreach( _command IN LISTS _runtimeCommands )
    if( _command STREQUAL "glue-campaign" )
        set( _moduleArguments "-m cameo_glue_bridge" )
    elseif( _command STREQUAL "glue-cameo-audit" )
        set( _moduleArguments "-m glue_cameo.audit" )
    else()
        set( _moduleArguments "" )
    endif()
    if( WIN32 )
        configure_file( "${CMAKE_CURRENT_SOURCE_DIR}/cmake/client.cmd.in"
                        "${CMAKE_CURRENT_BINARY_DIR}/bin/${_command}.cmd" @ONLY )
        install( PROGRAMS "${CMAKE_CURRENT_BINARY_DIR}/bin/${_command}.cmd"
                 DESTINATION "${CMAKE_INSTALL_BINDIR}" )
    else()
        configure_file( "${CMAKE_CURRENT_SOURCE_DIR}/cmake/client.sh.in"
                        "${CMAKE_CURRENT_BINARY_DIR}/bin/${_command}" @ONLY )
        install( PROGRAMS "${CMAKE_CURRENT_BINARY_DIR}/bin/${_command}"
                 DESTINATION "${CMAKE_INSTALL_BINDIR}" )
    endif()
endforeach()

if( Java_Development_FOUND )
    get_filename_component( _javaCompiler "${Java_JAVAC_EXECUTABLE}" REALPATH )
    get_filename_component( _javaBin "${_javaCompiler}" DIRECTORY )
    get_filename_component( _jdk "${_javaBin}" DIRECTORY )
endif()
if( GLUE_CAMEO_BUILD_PLUGINS )
    if( NOT Java_Development_FOUND OR NOT GLUE_CAMEO_SDK_ROOT )
        message( FATAL_ERROR "Java plugin compilation needs a JDK and GLUE_CAMEO_SDK_ROOT." )
    endif()
    foreach( _client IN ITEMS configuration campaigns )
        if( _client STREQUAL "configuration" )
            set( _javaRoot "${CMAKE_CURRENT_SOURCE_DIR}/java" )
            set( _installDirectory "cameo_glue" )
        else()
            set( _javaRoot "${_bridgeRoot}/java" )
            set( _installDirectory "cameo_glue_bridge" )
        endif()
        file( GLOB_RECURSE _javaSources CONFIGURE_DEPENDS "${_javaRoot}/src/*.java" "${_javaRoot}/test/*.java" )
        add_custom_target( glue_cameo_${_client} ALL
            COMMAND "${Python3_EXECUTABLE}" "${_javaRoot}/build_plugin.py"
                --cameo-root "${GLUE_CAMEO_SDK_ROOT}" --jdk "${_jdk}"
                --output "${CMAKE_CURRENT_BINARY_DIR}/${_client}-build"
                --distribution-output "${CMAKE_CURRENT_BINARY_DIR}/${_client}-plugins"
            DEPENDS ${_javaSources} "${_javaRoot}/build_plugin.py" "${_javaRoot}/plugin.xml"
            VERBATIM )
        install( DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/${_client}-plugins/"
                 DESTINATION "${GLUE_CAMEO_DATA_DIR}/${_installDirectory}/plugin" )
    endforeach()
endif()

if( BUILD_TESTING )
    add_test( NAME GlueCameoCoreOnlyInstall
        COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/test/core_only_install.py"
            --build-dir "${CMAKE_CURRENT_BINARY_DIR}"
            --core-cli "${GLUE_CAMEO_CORE_CONFIG_CLI}"
            --cmake "${CMAKE_COMMAND}"
            --bindir "${CMAKE_INSTALL_BINDIR}" --datadir "${GLUE_CAMEO_DATA_DIR}"
            --output "${CMAKE_CURRENT_BINARY_DIR}/testing/core-only-install" )
    set_tests_properties( GlueCameoCoreOnlyInstall PROPERTIES LABELS "cameo;core-only;install" )
    get_filename_component( _coreBin "${GLUE_CAMEO_CORE_CONFIG_CLI}" DIRECTORY )
    find_program( GLUE_CAMEO_CORE_RUNNER NAMES gluecli gluecli.cmd HINTS "${_coreBin}" REQUIRED )
    add_test( NAME GlueCameoCoreOnlyCampaign
        COMMAND "${Python3_EXECUTABLE}" -m unittest discover
            -s "${_bridgeRoot}/test" -p test_core_only_campaign.py -v )
    set_tests_properties( GlueCameoCoreOnlyCampaign PROPERTIES
        ENVIRONMENT "PYTHONPATH=${_bridgeRoot};GLUE_CAMEO_TEST_CORE_CLI=${GLUE_CAMEO_CORE_RUNNER}"
        LABELS "cameo;core-only;campaigns" )
    if( Java_Development_FOUND )
        add_test( NAME GlueCameoCoreOnlySemanticMapping
            COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/java/build_plugin.py"
                --pure-tests --jdk "${_jdk}"
                --output "${CMAKE_CURRENT_BINARY_DIR}/java-tests"
                --write-core-request "${CMAKE_CURRENT_BINARY_DIR}/resolved-core-request.json" )
        set_tests_properties( GlueCameoCoreOnlySemanticMapping PROPERTIES FIXTURES_SETUP GlueCameoCoreRequest )
        add_test( NAME GlueCameoCoreOnlyNativeBoundary
            COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/test/native_core_smoke.py"
                --request "${CMAKE_CURRENT_BINARY_DIR}/resolved-core-request.json"
                --configuration-cli "${GLUE_CAMEO_CORE_CONFIG_CLI}"
                --output "${CMAKE_CURRENT_BINARY_DIR}/testing/native-core" )
        set_tests_properties( GlueCameoCoreOnlyNativeBoundary PROPERTIES FIXTURES_REQUIRED GlueCameoCoreRequest )
        add_test( NAME GlueCameoCoreOnlyCampaignLaunch
            COMMAND "${Python3_EXECUTABLE}" "${_bridgeRoot}/java/build_plugin.py"
                --pure-tests --jdk "${_jdk}"
                --output "${CMAKE_CURRENT_BINARY_DIR}/campaign-java-tests" )
    endif()
endif()
