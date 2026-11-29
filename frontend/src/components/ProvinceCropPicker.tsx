import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import type { Options } from '../types'

interface Props {
  options: Options
  province: string // '' means nothing chosen yet
  crop: string
  onProvinceChange: (province: string) => void
  onCropChange: (crop: string) => void
}

// Two dropdowns in the inputs card. The choice lives in App, so every section shares it.
function ProvinceCropPicker({ options, province, crop, onProvinceChange, onCropChange }: Props) {
  return (
    <div className="flex flex-wrap gap-4">
      <Picker label="Province" placeholder="Choose a province" value={province} items={options.provinces} onChange={onProvinceChange} />
      <Picker label="Crop" placeholder="Choose a crop" value={crop} items={options.crops} onChange={onCropChange} />
    </div>
  )
}

function Picker({ label, placeholder, value, items, onChange }: {
  label: string
  placeholder: string
  value: string
  items: string[]
  onChange: (value: string) => void
}) {
  return (
    <label className="flex flex-col gap-1 text-sm text-muted-foreground">
      {label}
      {/* undefined (not '') shows the placeholder; once picked, it cannot go back to empty, as before. */}
      <Select value={value || undefined} onValueChange={onChange}>
        <SelectTrigger className="w-56 bg-background text-foreground" aria-label={label}>
          <SelectValue placeholder={placeholder} />
        </SelectTrigger>
        <SelectContent className="z-[1200]">
          {items.map((name) => <SelectItem key={name} value={name}>{name}</SelectItem>)}
        </SelectContent>
      </Select>
    </label>
  )
}

export default ProvinceCropPicker
