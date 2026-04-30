import KanbanBoard from "./KanbanBoard";

export default async function PipelinePage() {
  const icpId = process.env.DEFAULT_ICP_ID;
  return <KanbanBoard icpId={icpId} />;
}
