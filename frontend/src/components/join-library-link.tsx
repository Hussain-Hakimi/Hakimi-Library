"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AUTH_STATE_CHANGE_EVENT, currentUser } from "@/lib/auth";

type Props = {
  signedInLabel: string;
  signedOutLabel: string;
  className?: string;
};

export function JoinLibraryLink({ signedInLabel, signedOutLabel, className }: Props) {
  const [signedIn, setSignedIn] = useState(false);
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    let active = true;
    const refresh = () => {
      currentUser()
        .then(() => { if (active) setSignedIn(true); })
        .catch(() => { if (active) setSignedIn(false); })
        .finally(() => { if (active) setChecked(true); });
    };
    refresh();
    window.addEventListener(AUTH_STATE_CHANGE_EVENT, refresh);
    return () => {
      active = false;
      window.removeEventListener(AUTH_STATE_CHANGE_EVENT, refresh);
    };
  }, []);

  if (!checked) {
    return <span className={className} aria-busy="true">{signedOutLabel}</span>;
  }

  return (
    <Link href={signedIn ? "/library" : "/register?next=%2Flibrary"} className={className}>
      {signedIn ? signedInLabel : signedOutLabel}<span aria-hidden="true">↗</span>
    </Link>
  );
}
