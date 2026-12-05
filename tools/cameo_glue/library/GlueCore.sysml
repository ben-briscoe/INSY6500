package GlueCore {
    doc /* Reusable Glue configuration foundation, contract 2026.11.1. Native
       bindings and numeric IO units are declared in glue-core.json. This
       library describes composition; it contains no simulation implementation.
       Scalar numeric attributes are interpreted using those explicit unit
       bindings. No clock or model is initialized by inspecting this library. */
    private import ScalarValues::*;

    part def Object {
        doc /* glue::Object. Instance names and stable semantic IDs identify
           usages, rather than introducing a second model-name input. */
        attribute initOrder : Integer[0..1];
        attribute outputPath : String[0..1] { doc /* Native model output directory. */ }
    }

    abstract part def IClock {
        doc /* Raw glue::IClock API; not a constructible model. */
    }

    abstract part def ObjectContainer {
        doc /* Native composition mixin, not an ObjectFactory-registered type.
           Each owned object is added once to its enclosing native container.
           Reference usages do not create another physical/native object. */
        part objects : Object[0..*] ordered;
    }

    part def TemporalObject :> Object {
        attribute rate : Real[0..1] { doc /* Hz */ }
        attribute tstart : Real[0..1] { doc /* s */ }
        attribute tstop : Real[0..1] { doc /* s */ }
        attribute enableProfiling : Boolean[0..1];
    }

    part def OrderObject :> TemporalObject {
        attribute order : Integer[0..1];
    }

    part def Clock :> IClock, Object {
        doc /* Native clock reference. System owns simulation rate/start/stop;
           these are not writable Clock inputs. */
        attribute utcRefTime : String[0..1];
    }

    part def RTClock :> Clock {
        doc /* glue::RTClock. Optional wall-clock pacing extends Clock;
           simulation frame rate/start/stop still belong to System. */
        attribute realtime : Boolean[0..1];
        attribute realtimerates : Real[0..*] ordered { doc /* Hz; native realtime synchronization rates. */ }
        attribute wallClockStartUTC : String[0..1] { doc /* YYYY-mm-dd HH:MM:SS */ }
        attribute processingdelay : Real[0..1] { doc /* ns; realtime sleep-calculation CPU delay. */ }
    }

    part def System :> TemporalObject, ObjectContainer {
        doc /* A native system owns its frame clock. An explicit clock usage may
           be bound here; if omitted, the Core configuration service prepares
           the native default clock using the system's timing settings. */
        ref part clock : IClock[0..1];
    }

    part def Subsystem :> OrderObject, ObjectContainer;

    part def ModelLogger :> OrderObject {
        doc /* glue::ModelLogger. Core model-output logger with the inherited
           temporal scheduling, execution order and output settings. */
    }

    part def Executor :> Object {
        doc /* Native execution root. Only systems are directly owned here;
           models and nested subsystems belong to those systems. */
        attribute seed : Integer[0..1];
        attribute threaded : Boolean[0..1];
        attribute enableOutput : Boolean[0..1];
        attribute tstart : Real[0..1] { doc /* s */ }
        attribute tstop : Real[0..1] { doc /* s */ }
        attribute threadSynchronized : Boolean[0..1];
        attribute threadSyncRate : Real[0..1] { doc /* Hz */ }
        attribute realtimeLogging : Boolean[0..1];
        attribute clevel : String[0..1];
        attribute flevel : String[0..1];
        attribute logfilename : String[0..1];
        part systems : System[1..*] ordered;
    }
}
