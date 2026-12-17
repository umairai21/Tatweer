import { Component } from "react";
import i18n from "../i18n";
import { BigButton, Note } from "./ui";

/** Shows a message and a reload button instead of a blank page when a screen crashes. */
export default class ErrorBoundary extends Component<{ children: React.ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="mx-auto max-w-xl space-y-3 p-4">
        <Note kind="warn">{i18n.t("common.error_generic")}</Note>
        <BigButton onClick={() => window.location.reload()}>{i18n.t("common.retry")}</BigButton>
      </div>
    );
  }
}
