import { useRef, useState } from "react";



import type { LuminaraBrainTier } from "../../../shared/types";

import { friendlyError, onboardingApi } from "../../lib/api/onboarding-api";

import { ensureLocalBackend } from "../../lib/ensure-backend";

import { BRAIN_OPTIONS } from "./constants";

import { ProgressBar, PrimaryButton } from "./components/ui";



type Props = {

  selected?: LuminaraBrainTier;

  onSelect: (tier: LuminaraBrainTier) => void;

  onComplete: () => void;

};



export function OnboardingModelChoice({

  selected,

  onSelect,

  onComplete,

}: Props) {

  const [downloading, setDownloading] = useState(false);

  const [progress, setProgress] = useState(0);

  const [error, setError] = useState<string | null>(null);

  const [resolvedModel, setResolvedModel] = useState<string | null>(null);

  const tickRef = useRef<number | null>(null);



  const tier = selected ?? "balanced";



  const clearTick = () => {

    if (tickRef.current) {

      window.clearInterval(tickRef.current);

      tickRef.current = null;

    }

  };



  const download = async () => {

    setError(null);

    setDownloading(true);

    setProgress(8);

    const opt = BRAIN_OPTIONS.find((b) => b.tier === tier)!;



    tickRef.current = window.setInterval(() => {

      setProgress((p) => Math.min(p + 3, 90));

    }, 1200);



    try {

      await ensureLocalBackend();



      const ollama = await window.luminara.ollama.getStatus();

      if (!ollama.installed) {

        throw new Error(

          "Ollama is not installed. Go back to Step 3 or install from https://ollama.com/download, then try again."

        );

      }

      if (!ollama.running) {

        throw new Error(

          "Ollama is installed but not running. Start Ollama from the Start menu, wait until it shows Running, then try again."

        );

      }



      try {

        const preview = await onboardingApi.resolveModel(opt.modelTag);

        if (preview.resolved) {

          setResolvedModel(preview.resolved);

        }

        if (preview.already_installed) {

          clearTick();

          setProgress(100);

          await new Promise((r) => setTimeout(r, 300));

          onComplete();

          return;

        }

      } catch {

        /* resolve-model optional on older backends */

      }



      const result = await window.luminara.setup.pullModel(tier);

      if (!result.success) {

        throw new Error(

          result.error ||

            "Model setup did not complete. Check Ollama is running and you have disk space, then try again."

        );

      }



      if (result.model) {

        setResolvedModel(result.model);

      }



      clearTick();

      setProgress(100);

      await new Promise((r) => setTimeout(r, 400));

      onComplete();

    } catch (err) {

      clearTick();

      setProgress(0);

      setError(friendlyError(err));

    } finally {

      setDownloading(false);

    }

  };



  return (

    <div className="space-y-6">

      <div>

        <h2 className="font-display text-2xl text-white">Choose your Luminara Brain</h2>

        <p className="mt-2 font-body text-sm text-luminara-muted">

          This is the private AI that powers everything. It runs on your configured

          Ollama host (local or VPS) — nothing is sent to the public cloud.

        </p>

      </div>



      <div className="grid gap-3">

        {BRAIN_OPTIONS.map((opt) => {

          const active = tier === opt.tier;

          return (

            <button

              key={opt.tier}

              type="button"

              disabled={downloading}

              onClick={() => onSelect(opt.tier)}

              className={`rounded-xl border p-4 text-left transition ${

                active

                  ? "border-luminara-gold bg-luminara-gold/10 shadow-lg shadow-luminara-gold/10"

                  : "border-luminara-border bg-luminara-surface hover:border-luminara-gold/40"

              }`}

            >

              <div className="flex items-center justify-between">

                <span className="font-display text-xl text-luminara-gold">

                  {opt.title}

                </span>

                {opt.default && (

                  <span className="rounded-full bg-luminara-gold/20 px-2 py-0.5 font-body text-xs text-luminara-gold">

                    Recommended

                  </span>

                )}

              </div>

              <p className="mt-1 font-body text-sm text-white/90">{opt.subtitle}</p>

              <p className="mt-2 font-body text-xs text-luminara-muted">

                {opt.ramLabel}

              </p>

            </button>

          );

        })}

      </div>



      {resolvedModel && !downloading && (

        <p className="font-body text-xs text-luminara-gold">

          Active model: {resolvedModel}

        </p>

      )}



      {downloading && (

        <div className="animate-fade-in space-y-2">

          <p className="font-body text-sm text-luminara-gold">

            Connecting to Ollama and preparing your brain — one-time setup (may take

            several minutes on first download)

          </p>

          <ProgressBar percent={progress} />

        </div>

      )}



      {error && (

        <div className="space-y-2">

          <p className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 font-body text-sm text-red-200">

            {error}

          </p>

          <button

            type="button"

            className="font-body text-sm text-luminara-gold underline"

            onClick={() => void window.luminara.system.openExternal("https://ollama.com/download")}

          >

            Open Ollama download page

          </button>

        </div>

      )}



      {!downloading && (

        <div className="flex flex-wrap gap-3">

          <PrimaryButton onClick={() => void download()} className="w-full sm:w-auto">

            Download & continue

          </PrimaryButton>

          {resolvedModel && (

            <button

              type="button"

              className="btn-ghost font-body text-sm"

              onClick={() => onComplete()}

            >

              Skip — already set up

            </button>

          )}

        </div>

      )}

    </div>

  );

}


