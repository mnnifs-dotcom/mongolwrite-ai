"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";

import {
  claimRestoreAccount,
  fetchRestoreAccounts,
  type AuthUser,
  type RestoreAccountPublic,
} from "@/lib/api";
import { loginWithGooglePopup } from "@/lib/googleLogin";

type PaymentRestorePanelProps = {
  user: AuthUser | null;
  clientId: string | null;
  onUserChange?: (user: AuthUser) => void;
  onClose?: () => void;
};

export function PaymentRestorePanel({
  user,
  clientId,
  onUserChange,
  onClose,
}: PaymentRestorePanelProps) {
  const [open, setOpen] = useState(false);
  const [accounts, setAccounts] = useState<RestoreAccountPublic[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [last4, setLast4] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadAccounts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const page = await fetchRestoreAccounts();
      setAccounts(page.items);
      if (page.items.length === 1) {
        setSelectedId(page.items[0].id);
      }
    } catch (err) {
      setAccounts([]);
      setError(err instanceof Error ? err.message : "Жагсаалт уншигдсангүй");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!open || !user) return;
    void loadAccounts();
  }, [open, user, loadAccounts]);

  async function ensureAuthed(): Promise<AuthUser> {
    if (user) return user;
    if (!clientId) {
      throw new Error("Google нэвтрэлт бэлэн биш. Хуудсыг шинэчилээд дахин оролдоно уу.");
    }
    const next = await loginWithGooglePopup(clientId);
    onUserChange?.(next);
    window.dispatchEvent(new Event("mw-auth-changed"));
    return next;
  }

  async function onOpen() {
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      await ensureAuthed();
      setOpen(true);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Нэвтэрч чадсангүй";
      if (!message.includes("цуцлагдлаа")) setError(message);
    } finally {
      setBusy(false);
    }
  }

  function onCancel() {
    setOpen(false);
    setLast4("");
    setSelectedId("");
    setError(null);
    setSuccess(null);
    onClose?.();
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!selectedId) {
      setError("Өөрийн дансаа сонгоно уу");
      return;
    }
    const digits = last4.replace(/\D/g, "");
    if (digits.length !== 4) {
      setError("Төгсгөлийн 4 орон оруулна уу");
      return;
    }
    setBusy(true);
    setError(null);
    setSuccess(null);
    try {
      const result = await claimRestoreAccount({
        account_id: selectedId,
        last4: digits,
      });
      setSuccess(result.message);
      onUserChange?.(result.user);
      window.dispatchEvent(new Event("mw-auth-changed"));
      setAccounts((rows) => rows.filter((row) => row.id !== selectedId));
      setSelectedId("");
      setLast4("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Сэргээхэд алдаа гарлаа");
    } finally {
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <div className="mw-restore">
        {error ? <p className="mw-report-error">{error}</p> : null}
        <button
          type="button"
          className="mw-btn mw-restore-open"
          disabled={busy}
          onClick={() => void onOpen()}
        >
          {busy ? "Нэвтэрч байна…" : "Өмнөх төлбөр сэргээх"}
        </button>
        <p className="mw-muted mw-restore-hint">
          Өмнө QPay-ээр төлсөн бол банкны дансны төгсгөлийн 4 оронгоор 3 сарын эрх нээнэ.
        </p>
      </div>
    );
  }

  return (
    <div className="mw-restore mw-restore-panel">
      <div className="mw-restore-head">
        <h2>Өмнөх төлбөр сэргээх</h2>
        <button type="button" className="mw-btn" onClick={onCancel}>
          Хаах
        </button>
      </div>
      <p className="mw-muted">
        Жагсаалтаас өөрийн дансаа сонгоод төгсгөлийн <strong>4 орон</strong>-оо оруулна уу.
        Таарвал 3 сарын эрх нээгдэнэ.
      </p>

      {loading ? <p className="mw-muted">Жагсаалт уншиж байна…</p> : null}
      {error ? <p className="mw-report-error">{error}</p> : null}
      {success ? <p className="mw-restore-success">{success}</p> : null}

      {!loading && accounts.length === 0 && !success ? (
        <p className="mw-muted">
          Одоогоор сэргээх данс алга. Жагсаалт бэлэн болмогц энд харагдана.
        </p>
      ) : null}

      {accounts.length > 0 ? (
        <form className="mw-restore-form" onSubmit={(event) => void onSubmit(event)}>
          <label>
            Данс сонгох
            <select
              value={selectedId}
              onChange={(event) => setSelectedId(event.target.value)}
              required
            >
              <option value="">— сонгох —</option>
              {accounts.map((row) => (
                <option key={row.id} value={row.id}>
                  {row.masked}
                </option>
              ))}
            </select>
          </label>
          <label>
            Төгсгөлийн 4 орон
            <input
              inputMode="numeric"
              autoComplete="one-time-code"
              maxLength={4}
              pattern="[0-9]{4}"
              placeholder="••••"
              value={last4}
              onChange={(event) =>
                setLast4(event.target.value.replace(/\D/g, "").slice(0, 4))
              }
              required
            />
          </label>
          <button
            type="submit"
            className="mw-seo-cta mw-seo-cta-inline"
            disabled={busy || !selectedId || last4.length !== 4}
          >
            {busy ? "Шалгаж байна…" : "Баталгаажуулах"}
          </button>
        </form>
      ) : null}
    </div>
  );
}
