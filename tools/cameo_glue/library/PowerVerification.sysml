package GluePowerVerification {
    doc /* Bounded non-optical Foundation proof using existing Glue Models
       Power components. This is an exporter test fixture, not an AO study
       layout. IO units and native reference bindings are explicit in
       glue-models-power-example.json; no independent electrical solver exists
       in this library. */
    private import ScalarValues::*;
    private import GlueCore::*;

    abstract part def BatteryApi;
    abstract part def LoadApi;

    part def Load :> LoadApi, OrderObject {
        doc /* Native power::Load base. Its optional switch and constant-power
           setting are outside this small fixture's exposed feature subset. */
    }

    part def Battery :> OrderObject, BatteryApi {
        attribute capacity : Real { doc /* J */ }
        attribute soc : Real;
        attribute voltage : Real { doc /* V */ }
        attribute minSoC : Real;
        ref part loads : LoadApi[1..*] ordered;
    }

    part def ConstantCurrentLoad :> Load {
        attribute current : Real { doc /* A */ }
        ref part battery : BatteryApi[1];
    }

    part verification : Executor {
        :>> seed = 314159;
        part :>> systems[1] {
            doc /* System timing controls its implicit default clock. No Clock
               object or Clock timing inputs are authored by this fixture. */
            :>> rate = 10;
            :>> tstart = 0;
            :>> tstop = 1;
            part :>> objects : Subsystem[1] {
                part supply : Battery {
                    :>> order = 2;
                    :>> capacity = 1500;
                    :>> soc = 1;
                    :>> voltage = 150;
                    :>> minSoC = 0.05;
                    :>> loads = (demand);
                }
                part demand : ConstantCurrentLoad {
                    :>> order = 1;
                    :>> current = 10;
                    :>> battery = supply;
                }
            }
        }
    }
}
