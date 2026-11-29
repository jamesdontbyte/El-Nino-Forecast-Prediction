// "+1.2" or "-4.5", so a rise and a fall are easy to tell apart. Used for ONI changes and percentage points.
export const signed = (value: number, digits = 1) => `${value > 0 ? "+" : ""}${value.toFixed(digits)}`;

// "+1.2%" or "-4.5%".
export const signedPercent = (value: number) => `${signed(value)}%`;
