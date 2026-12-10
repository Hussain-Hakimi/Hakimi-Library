"use client";

import Script from "next/script";
import { useEffect, useRef, useState } from "react";

type GoogleCredentialResponse = { credential: string };
type GoogleButtonOptions = {
  type?: "standard";
  theme?: "outline" | "filled_blue" | "filled_black";
  size?: "large" | "medium" | "small";
  text?: "signin_with" | "signup_with" | "continue_with" | "signin";
  shape?: "rectangular" | "pill" | "circle" | "square";
  width?: number;
  logo_alignment?: "left" | "center";
};
type GoogleIdConfiguration = {
  client_id: string;
  // eslint-disable-next-line no-unused-vars
  callback: (...args: [GoogleCredentialResponse]) => void;
  context?: "signin" | "signup" | "use";
  cancel_on_tap_outside?: boolean;
};
type GoogleIdentityApi = {
  // eslint-disable-next-line no-unused-vars
  initialize: (...args: [GoogleIdConfiguration]) => void;
  // eslint-disable-next-line no-unused-vars
  renderButton: (...args: [HTMLElement, GoogleButtonOptions]) => void;
};

declare global {
  // eslint-disable-next-line no-unused-vars
  interface Window {
    google?: {
      accounts: {
        id: GoogleIdentityApi;
      };
    };
  }
}

type Props = {
  // eslint-disable-next-line no-unused-vars
  onCredential: (credential: string) => void;
  text?: "signin_with" | "signup_with" | "continue_with";
};

export function GoogleSignInButton({ onCredential, text = "continue_with" }: Props) {
  const clientId = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID;
  const containerRef = useRef<HTMLDivElement>(null);
  const callbackRef = useRef(onCredential);
  const [scriptReady, setScriptReady] = useState(false);

  useEffect(() => {
    callbackRef.current = onCredential;
  }, [onCredential]);

  useEffect(() => {
    if (!clientId || !scriptReady || !window.google || !containerRef.current) return;

    containerRef.current.replaceChildren();
    window.google.accounts.id.initialize({
      client_id: clientId,
      callback: (...args) => callbackRef.current(args[0].credential),
      context: text === "signup_with" ? "signup" : "signin",
      cancel_on_tap_outside: true,
    });
    window.google.accounts.id.renderButton(containerRef.current, {
      type: "standard",
      theme: "outline",
      size: "large",
      text,
      shape: "pill",
      width: 320,
      logo_alignment: "left",
    });
  }, [clientId, scriptReady, text]);

  if (!clientId) return null;

  return (
    <div className="google-signin-wrap">
      <Script
        src="https://accounts.google.com/gsi/client"
        strategy="afterInteractive"
        onReady={() => setScriptReady(true)}
      />
      <div ref={containerRef} className="google-signin-button" aria-label="Continue with Google" />
    </div>
  );
}
