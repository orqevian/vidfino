import {createDarkTheme, createLightTheme} from "@fluentui/react-components";
import type {BrandVariants} from "@fluentui/react-components";

const vidfinoBrand: BrandVariants = {
  10: "#02100F",
  20: "#042220",
  30: "#073532",
  40: "#094A45",
  50: "#0B5D57",
  60: "#0D6962",
  70: "#0E7068",
  80: "#0F766E",
  90: "#148C82",
  100: "#1AA395",
  110: "#2EB8A9",
  120: "#5EEAD4",
  130: "#83EFDF",
  140: "#ABF5EA",
  150: "#D0FAF3",
  160: "#EDFEFA",
};

const surfaces = {
  fontFamilyBase: '"Segoe UI", Arial, sans-serif',
  borderRadiusSmall: "8px",
  borderRadiusMedium: "12px",
  borderRadiusLarge: "16px",
  borderRadiusXLarge: "20px",
  shadow2: "none", shadow4: "none", shadow8: "none",
  shadow16: "none", shadow28: "none", shadow64: "none",
};

export const morrowLightTheme = {
  ...createLightTheme(vidfinoBrand), ...surfaces,
  colorNeutralBackground1: "#FFFFFF",
  colorNeutralBackground2: "#F8F9F6",
  colorNeutralBackground3: "#EAF0EB",
  colorNeutralForeground1: "#182825",
  colorNeutralForeground2: "#52645F",
  colorNeutralForeground3: "#61716A",
  colorNeutralStroke1: "#C2CEC7",
  colorNeutralStroke2: "#E1E7E2",
  colorBrandBackground2: "#E9F4ED",
};
export const morrowDarkTheme = {
  ...createDarkTheme(vidfinoBrand), ...surfaces,
  colorNeutralBackground1: "#252729",
  colorNeutralBackground2: "#202124",
  colorNeutralBackground3: "#303336",
  colorNeutralForeground1: "#E8EAED",
  colorNeutralForeground2: "#BDC1C6",
  colorNeutralForeground3: "#A6ADB5",
  colorNeutralStroke1: "#51565C",
  colorNeutralStroke2: "#3B3F43",
  colorBrandBackground2: "#173D37",
  colorBrandForeground1: vidfinoBrand[120],
  colorBrandForeground2: vidfinoBrand[130],
};
