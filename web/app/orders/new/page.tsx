"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";

export default function NewOrderPage() {
  const router = useRouter();
  const [productIds, setProductIds] = useState("sku-1, sku-2");
  const [amount, setAmount] = useState("99.50");
  const [submitting, setSubmitting] = useState(false);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setSubmitting(true);
    try {
      const order = await api.createOrder({
        product_ids: productIds
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        amount: parseFloat(amount),
      });
      toast.success("Order created");
      router.push(`/orders/${order.id}`);
    } catch (e) {
      if (e instanceof ApiError) {
        const body = e.body as { message?: string };
        toast.error(body.message ?? `HTTP ${e.status}`);
      } else {
        toast.error((e as Error).message);
      }
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-md space-y-6">
      <Link
        href="/"
        className="inline-flex items-center text-sm text-fg-muted transition hover:text-fg"
      >
        ← Cancel
      </Link>

      <div>
        <h1 className="text-2xl font-semibold tracking-tight">New order</h1>
        <p className="mt-1 text-sm text-fg-muted">
          Creates an order in the{" "}
          <span className="font-medium text-fg">Pending</span> state.
        </p>
      </div>

      <form
        onSubmit={onSubmit}
        className="space-y-5 rounded-xl border border-border bg-bg-subtle/30 p-6"
      >
        <div>
          <label htmlFor="products" className="text-sm font-medium">
            Product IDs
          </label>
          <input
            id="products"
            type="text"
            required
            value={productIds}
            onChange={(e) => setProductIds(e.target.value)}
            placeholder="sku-1, sku-2"
            className="mt-1.5 block w-full rounded-md border-0 bg-bg px-3 py-2 text-sm text-fg caret-fg shadow-sm ring-1 ring-inset ring-border focus:ring-2 focus:ring-inset focus:ring-accent"
          />
          <p className="mt-1 text-xs text-fg-subtle">
            Comma-separated list of SKUs.
          </p>
        </div>

        <div>
          <label htmlFor="amount" className="text-sm font-medium">
            Amount
          </label>
          <div className="relative mt-1.5">
            <span className="pointer-events-none absolute inset-y-0 left-3 flex items-center text-sm text-fg-subtle">
              $
            </span>
            <input
              id="amount"
              type="number"
              step="0.01"
              min="0.01"
              required
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              className="block w-full rounded-md border-0 bg-bg pl-7 pr-3 py-2 text-sm text-fg caret-fg tabular-nums shadow-sm ring-1 ring-inset ring-border focus:ring-2 focus:ring-inset focus:ring-accent"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-md bg-accent px-4 py-2 text-sm font-medium text-accent-fg shadow-sm transition hover:bg-accent-hover disabled:opacity-50 focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg"
        >
          {submitting ? "Creating..." : "Create order"}
        </button>
      </form>
    </div>
  );
}
