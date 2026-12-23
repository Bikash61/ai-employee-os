import { PageHeader, Table, Tag } from "@/components/ui";

const MODULES: [string, string, string][] = [
  ["Sales pipeline", "Leads, scoring, meetings, proposals and won or lost deals", "Next"],
  ["Lead research", "Finding and checking businesses, with a source for every contact detail", "Next"],
  ["Outreach", "Sending approved messages and sorting replies. Agents can already draft them as tasks", "Next"],
  ["Workflow builder", "Visual, repeatable sequences with conditions and approvals", "Later"],
  ["Products", "Roadmaps, backlogs, bugs and releases. The ten product teams already exist", "Later"],
  ["Marketing and growth", "Campaigns, content calendars and experiments", "Later"],
  ["Client workspaces", "Documents, meeting notes and reports. Clients, projects and agent access already work", "Later"],
  ["Finance and analytics", "Revenue, invoices, costs and profitability", "Later"],
  ["Integrations", "HubSpot, Google Workspace, Make, n8n and email", "Later"],
];

export default function InDevelopment() {
  return (
    <>
      <PageHeader title="In development" intro="These parts of Agency OS aren't built yet. They will join the menu when they work." />
      <Table head={["Module", "What it will do", "When"]}>
        {MODULES.map(([name, about, when]) => <tr key={name}><td className="min-w-44 font-semibold">{name}</td><td className="min-w-64">{about}</td><td><Tag tone={when === "Next" ? "blue" : "plain"}>{when}</Tag></td></tr>)}
      </Table>
    </>
  );
}
