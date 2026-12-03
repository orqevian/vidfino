import {Button, makeStyles, Spinner, tokens, Tooltip} from "@fluentui/react-components";
import {ChevronRight12Regular} from "@fluentui/react-icons";
import type {DesktopConnectionState} from "../../shared/types";

const useStyles = makeStyles({
  button: {minWidth: 0, minHeight: "22px", padding: 0, gap: "6px", justifyContent: "flex-start",
    fontSize: "12px", lineHeight: "18px", fontWeight: 400, color: tokens.colorNeutralForeground3,
    borderRadius: "4px", whiteSpace: "nowrap", "&:hover": {color: tokens.colorBrandForeground1}},
  dot: {width: "6px", height: "6px", borderRadius: "50%", flexShrink: 0, backgroundColor: tokens.colorNeutralForeground3},
  ready: {backgroundColor: tokens.colorBrandForeground1},
  label: {overflow: "hidden", textOverflow: "ellipsis", minWidth: 0},
  arrow: {display: "flex", flexShrink: 0},
});

export function ConnectionStatus({state, pendingCount, onConfigure}: {
  state: DesktopConnectionState;
  pendingCount: number;
  onConfigure: () => void;
}) {
  const styles = useStyles();
  const isWorking = state === "connecting" || state === "authenticating";
  const key = state === "connected" ? "connected" : isWorking ? "connecting" : "notConnected";
  // Old unpacked installations can retain an older locale cache until Reload.
  const label = chrome.i18n.getMessage(key) || chrome.i18n.getMessage("notConnected") || "Not connected";
  const configureLabel = chrome.i18n.getMessage("connectionConfig") || chrome.i18n.getMessage("settings") || "Settings";
  return (
    <Tooltip content={configureLabel} relationship="description">
      <Button appearance="transparent" className={styles.button} onClick={onConfigure}
        data-connection-state={state} aria-label={`${configureLabel}: ${label}`}>
        {isWorking ? <Spinner size="extra-tiny" /> : <span className={`${styles.dot} ${state === "connected" ? styles.ready : ""}`} />}
        <span className={styles.label}>{label}{pendingCount > 0 ? ` (${pendingCount})` : ""}</span>
        <span className={styles.arrow}><ChevronRight12Regular /></span>
      </Button>
    </Tooltip>
  );
}
