import type {SelectTabData} from "@fluentui/react-components";
import {Button, makeStyles, Tab, TabList, tokens, Tooltip} from "@fluentui/react-components";
import {OpenRegular, SettingsRegular} from "@fluentui/react-icons";
import type {DesktopConnectionState, PopupView} from "../../shared/types";
import {ConnectionStatus} from "./ConnectionStatus";
import {IS_STORE_BUILD} from "../../shared/distribution";

const useStyles = makeStyles({
  root: {padding: "16px 16px 0", flexShrink: 0, backgroundColor: tokens.colorNeutralBackground1,
    borderBottom: `1px solid ${tokens.colorNeutralStroke2}`},
  brandRow: {display: "flex", alignItems: "center", gap: "12px", marginBottom: "12px"},
  logo: {width: "32px", height: "32px", flexShrink: 0},
  brand: {flex: 1, minWidth: 0},
  title: {fontSize: "20px", fontWeight: 700, lineHeight: "24px", letterSpacing: "-0.7px"},
  titleLight: {fontWeight: 400},
  titleDot: {color: tokens.colorBrandForeground1},
  tools: {display: "flex", alignItems: "center", gap: "2px", flexShrink: 0},
  tool: {minWidth: "32px", height: "32px", borderRadius: "8px", color: tokens.colorNeutralForeground3},
  selected: {backgroundColor: tokens.colorNeutralBackground2, color: tokens.colorBrandForeground1},
  nav: {padding: 0, display: "flex", gap: "8px",
    "& [role=tab]": {flex: 1, justifyContent: "center", minWidth: 0, padding: "10px 0 12px", whiteSpace: "nowrap", borderRadius: 0},
    "& .fui-Tab__content": {fontSize: "12px", lineHeight: "18px"},
    "& [aria-selected=true]": {color: tokens.colorBrandForeground1}},
});

const NAV_ITEMS: Array<{key: Extract<PopupView, "tasks" | "resources" | "images" | "advanced">; label: string}> = [
  {key: "tasks", label: chrome.i18n.getMessage("navTasks")},
  {key: "resources", label: chrome.i18n.getMessage("navResources")},
  {key: "images", label: chrome.i18n.getMessage("navImages")},
  {key: "advanced", label: chrome.i18n.getMessage("navAdvanced")},
];

export function Header({currentView, connectionState, pendingTaskCount, onViewChange, onLaunchDesktop}: {
  currentView: PopupView;
  connectionState: DesktopConnectionState;
  pendingTaskCount: number;
  onViewChange: (view: PopupView) => void;
  onLaunchDesktop: () => void;
}) {
  const styles = useStyles();
  return (
    <header className={styles.root}>
      <div className={styles.brandRow}>
        <img className={styles.logo} src="mark.svg" alt="" />
        <div className={styles.brand}>
          <div className={styles.title} aria-label="VidFino">vid<span className={styles.titleLight}>fino</span><span className={styles.titleDot}>.</span></div>
          <ConnectionStatus state={connectionState} pendingCount={pendingTaskCount}
            onConfigure={() => onViewChange("settings")} />
        </div>
        <div className={styles.tools}>
          <Tooltip content={chrome.i18n.getMessage("openAppShort")} relationship="label">
            <Button className={styles.tool} appearance="subtle" icon={<OpenRegular />} onClick={onLaunchDesktop}
              aria-label={chrome.i18n.getMessage("openAppShort")} />
          </Tooltip>
          <Tooltip content={chrome.i18n.getMessage("settings")} relationship="label">
            <Button className={`${styles.tool} ${currentView === "settings" ? styles.selected : ""}`} appearance="subtle"
              icon={<SettingsRegular />} aria-label={chrome.i18n.getMessage("settings")} aria-pressed={currentView === "settings"}
              onClick={() => onViewChange(currentView === "settings" ? "tasks" : "settings")} />
          </Tooltip>
        </div>
      </div>
      <TabList data-popup-nav className={styles.nav} appearance="transparent" size="small" selectedValue={currentView}
        onTabSelect={(_event, data: SelectTabData) => onViewChange(data.value as PopupView)}>
        {NAV_ITEMS.filter(item => !IS_STORE_BUILD || item.key !== "advanced").map(item => <Tab key={item.key} value={item.key}>{item.label}</Tab>)}
      </TabList>
    </header>
  );
}
