import { useEffect, useRef, useState } from "react";
import { LogOut, UserPlus } from "lucide-react";

import { getAccounts } from "./api";

const initial = (email) => email.charAt(0).toUpperCase();

export default function AccountMenu({
  user,
  onSwitch,
  onAddAccount,
  onLogout,
  onLogoutAll,
}) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  // close when clicking outside or pressing Escape
  useEffect(() => {
    if (!open) return;

    const onClick = (event) => {
      if (!ref.current?.contains(event.target)) setOpen(false);
    };
    const onKey = (event) => {
      if (event.key === "Escape") setOpen(false);
    };

    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);

    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const others = open
    ? getAccounts().filter((account) => account.id !== user.id)
    : [];

  const choose = (action) => {
    setOpen(false);
    action();
  };

  return (
    <div className="account-menu" ref={ref}>
      <button
        className="profile"
        title={user.email}
        aria-label="Account menu"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        {initial(user.email)}
      </button>

      {open && (
        <div className="account-dropdown">
          <div className="account-item current">
            <span className="account-avatar">{initial(user.email)}</span>
            <span className="account-email">{user.email}</span>
            <small>Active</small>
          </div>

          {others.map((account) => (
            <button
              key={account.id}
              className="account-item"
              onClick={() => choose(() => onSwitch(account))}
            >
              <span className="account-avatar">{initial(account.email)}</span>
              <span className="account-email">{account.email}</span>
            </button>
          ))}

          <div className="account-divider" />

          <button className="account-item" onClick={() => choose(onAddAccount)}>
            <UserPlus size={16} />
            Add another account
          </button>

          <button className="account-item" onClick={() => choose(onLogout)}>
            <LogOut size={16} />
            Sign out
          </button>

          {others.length > 0 && (
            <button className="account-item" onClick={() => choose(onLogoutAll)}>
              <LogOut size={16} />
              Sign out of all accounts
            </button>
          )}
        </div>
      )}
    </div>
  );
}