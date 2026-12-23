import { AlertCircle, CheckCircle2, Clock3, LoaderCircle } from "lucide-react";

import type { ProcessingStatus } from "@/lib/types";

const statusDetails: Record<
  ProcessingStatus,
  { label: string; className: string; icon: typeof Clock3 }
> = {
  PENDING: { label: "Na fila", className: "status-pending", icon: Clock3 },
  PROCESSING: {
    label: "Processando",
    className: "status-processing",
    icon: LoaderCircle,
  },
  COMPLETED: { label: "Concluído", className: "status-completed", icon: CheckCircle2 },
  FAILED: { label: "Falhou", className: "status-failed", icon: AlertCircle },
};

export function StatusBadge({ status }: { status: ProcessingStatus }) {
  const details = statusDetails[status];
  const Icon = details.icon;

  return (
    <span className={`status-badge ${details.className}`}>
      <Icon aria-hidden="true" size={14} />
      {details.label}
    </span>
  );
}
