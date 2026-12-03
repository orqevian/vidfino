import type {ChangeEvent, InputHTMLAttributes} from "react";

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, "size" | "onChange" | "value"> & {
  size?: "small" | "medium";
  value: number;
  onChange?: (event: ChangeEvent<HTMLInputElement>, data: {value: number}) => void;
};

export function RangeSlider({size: _size, className = "", onChange, ...props}: Props) {
  return <input {...props} type="range" className={`vidfino-range ${className}`}
    onChange={event => onChange?.(event, {value: event.currentTarget.valueAsNumber})} />;
}
