import { Component, type ErrorInfo, type ReactNode } from "react";

type Props = { children: ReactNode };
type State = { error: Error | null };

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("[luminara] renderer crash", error, info.componentStack);
  }

  render() {
    if (this.state.error) {
      return (
        <div
          style={{
            minHeight: "100vh",
            padding: "2rem",
            background: "#0d0d0d",
            color: "#fff",
            fontFamily: "'DM Sans', system-ui, sans-serif",
          }}
        >
          <h1 style={{ color: "#c9a84c", fontSize: "1.5rem" }}>Luminara failed to load</h1>
          <p style={{ color: "#aaa", marginTop: "1rem" }}>{this.state.error.message}</p>
          <pre
            style={{
              marginTop: "1rem",
              padding: "1rem",
              background: "#1a1a1a",
              borderRadius: "8px",
              overflow: "auto",
              fontSize: "12px",
              color: "#e8c97a",
            }}
          >
            {this.state.error.stack}
          </pre>
          <button
            type="button"
            style={{
              marginTop: "1.5rem",
              padding: "0.75rem 1.25rem",
              background: "#c9a84c",
              color: "#0d0d0d",
              border: "none",
              borderRadius: "8px",
              fontWeight: 700,
              cursor: "pointer",
            }}
            onClick={() => window.location.reload()}
          >
            Reload
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
