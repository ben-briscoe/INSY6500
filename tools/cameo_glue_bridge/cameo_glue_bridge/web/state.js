// Shared session state. Drafts, inspected items and campaign membership are independent.
export const state = {
  runtime: null,
  suggestedDestination: "",
  revision: 0,
  definition: null,
  original: null,
  path: "",
  catalog: [],
  connected: false,
  locked: false,
  manifest: null,
  registered: null,
  plan: null,
  campaigns: [],
  campaignGroups: [],
  campaignGroup: null,
  campaignFilter: "all",
  campaignSearch: "",
  selected: null,
  status: null,
  transfers: [],
  page: "start",
  loadingCampaigns: false,
  inspectedLayout: null,
  retrievalCampaign: null,
  retrievalRangeValid: false,
  inspectedTransfer: null,
  inspectorTabs: {
    start: "layout",
    campaigns: "campaign",
    retrieve: "destination",
  },
};

const events = new EventTarget();
export function on(name, listener) {
  events.addEventListener(name, listener);
}
export function emit(name) {
  events.dispatchEvent(new Event(name));
}
