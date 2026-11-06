"use client";

import React, { useEffect, useState } from "react";
import { Loader2, AlertCircle, CheckCircle2 } from "lucide-react";
import { createPaymentOrder, capturePaymentOrder } from "@/lib/api";

interface PayPalCheckoutButtonProps {
  planId: string;
  planName: string;
  amount: number;
  currency: string;
  onSuccess: (details: any) => void;
  onError?: (err: any) => void;
  disabled?: boolean;
}

declare global {
  interface Window {
    paypal?: any;
  }
}

export function PayPalCheckoutButton({
  planId,
  planName,
  amount,
  currency = "USD",
  onSuccess,
  onError,
  disabled = false,
}: PayPalCheckoutButtonProps) {
  const [loading, setLoading] = useState<boolean>(true);
  const [sdkReady, setSdkReady] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isCapturing, setIsCapturing] = useState<boolean>(false);
  const [captureSuccess, setCaptureSuccess] = useState<boolean>(false);
  const containerId = `paypal-button-container-${planId}`;

  useEffect(() => {
    let isMounted = true;

    async function loadPayPalSdk() {
      try {
        setLoading(true);
        // Fetch client ID & mode from backend config
        const res = await fetch("/api/v1/payments/config");
        const config = await res.json();
        const clientId = config.client_id || process.env.NEXT_PUBLIC_PAYPAL_CLIENT_ID || "sb";

        // Check if script is already present
        if (window.paypal) {
          if (isMounted) {
            setSdkReady(true);
            setLoading(false);
          }
          return;
        }

        const scriptId = "paypal-js-sdk-script";
        let script = document.getElementById(scriptId) as HTMLScriptElement;

        if (!script) {
          script = document.createElement("script");
          script.id = scriptId;
          script.src = `https://www.paypal.com/sdk/js?client-id=${clientId}&currency=${currency}&intent=capture`;
          script.async = true;

          script.onload = () => {
            if (isMounted) {
              setSdkReady(true);
              setLoading(false);
            }
          };

          script.onerror = () => {
            if (isMounted) {
              setErrorMessage("Unable to load PayPal Checkout SDK. Please verify network connectivity or disable ad-blockers.");
              setLoading(false);
            }
          };

          document.body.appendChild(script);
        } else {
          script.addEventListener("load", () => {
            if (isMounted) {
              setSdkReady(true);
              setLoading(false);
            }
          });
        }
      } catch (err: any) {
        if (isMounted) {
          setErrorMessage(err.message || "Failed initializing payment configuration.");
          setLoading(false);
        }
      }
    }

    loadPayPalSdk();

    return () => {
      isMounted = false;
    };
  }, [currency]);

  useEffect(() => {
    if (!sdkReady || !window.paypal || disabled) return;

    const container = document.getElementById(containerId);
    if (!container) return;
    container.innerHTML = "";

    try {
      window.paypal
        .Buttons({
          style: {
            layout: "vertical",
            color: "gold",
            shape: "rect",
            label: "checkout",
            height: 40,
          },
          createOrder: async () => {
            setErrorMessage(null);
            try {
              const res = await createPaymentOrder(planId);
              return res.order_id;
            } catch (err: any) {
              setErrorMessage(err.message || "Failed to create checkout order with PayPal.");
              if (onError) onError(err);
              throw err;
            }
          },
          onApprove: async (data: any) => {
            setIsCapturing(true);
            try {
              const captureRes = await capturePaymentOrder(data.orderID);
              setIsCapturing(false);
              setCaptureSuccess(true);
              onSuccess(captureRes);
            } catch (err: any) {
              setIsCapturing(false);
              setErrorMessage(err.message || "Payment authorization capture failed on the backend.");
              if (onError) onError(err);
            }
          },
          onCancel: (data: any) => {
            setErrorMessage("Checkout cancelled by buyer.");
          },
          onError: (err: any) => {
            setErrorMessage("PayPal checkout experienced an unexpected error.");
            if (onError) onError(err);
          },
        })
        .render(`#${containerId}`);
    } catch (err: any) {
      setErrorMessage("Could not render PayPal Buttons.");
    }
  }, [sdkReady, planId, disabled, containerId]);

  if (captureSuccess) {
    return (
      <div className="flex items-center gap-2 p-3 bg-er-accent/10 border-2 border-er-accent text-er-accent rounded-er-md text-xs font-bold">
        <CheckCircle2 className="w-4 h-4 shrink-0" />
        <span>Payment Verified! Entitlements Unlocked.</span>
      </div>
    );
  }

  if (isCapturing) {
    return (
      <div className="flex items-center justify-center gap-2 p-3 bg-er-surface-alt border-2 border-er-border rounded-er-md text-xs font-mono font-bold text-er-text">
        <Loader2 className="w-4 h-4 animate-spin text-er-accent" />
        <span>Verifying & Capturing Order with PayPal...</span>
      </div>
    );
  }

  return (
    <div className="w-full space-y-2">
      {errorMessage && (
        <div className="flex items-start gap-2 p-2.5 bg-er-danger/10 border border-er-danger text-er-danger rounded-er-sm text-xs">
          <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
          <span>{errorMessage}</span>
        </div>
      )}

      {loading && (
        <div className="flex items-center justify-center gap-2 p-3 bg-er-surface border border-er-border/60 rounded-er-md text-xs text-er-text-secondary font-mono">
          <Loader2 className="w-4 h-4 animate-spin text-er-accent" />
          <span>Loading PayPal Checkout...</span>
        </div>
      )}

      <div
        id={containerId}
        className={`w-full min-h-[42px] ${disabled ? "opacity-40 pointer-events-none" : ""}`}
      />
    </div>
  );
}

