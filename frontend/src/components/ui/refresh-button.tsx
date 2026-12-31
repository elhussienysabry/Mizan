import { useQueryClient } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useToast } from "@/components/ui/toast-context";

export function RefreshButton({ label = "Refresh" }: { label?: string }) {
  const client = useQueryClient();
  const { push } = useToast();
  const [pending, setPending] = useState(false);

  return (
    <Button
      variant="outline"
      size="sm"
      loading={pending}
      icon={pending ? undefined : <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />}
      onClick={() => {
        setPending(true);
        void client
          .invalidateQueries()
          .then(() => {
            push("Workspace data refreshed.");
          })
          .catch(() => {
            push("Unable to refresh workspace data.", "danger");
          })
          .finally(() => setPending(false));
      }}
    >
      {label}
    </Button>
  );
}
