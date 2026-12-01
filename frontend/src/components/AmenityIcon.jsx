import { Bath, Car, ChefHat, Coffee, Dumbbell, PawPrint, Snowflake, Sparkles, Sun, Tv, WashingMachine, Waves, Wifi } from 'lucide-react'

const ICONS = {
  wifi: Wifi, snowflake: Snowflake, 'chef-hat': ChefHat, 'washing-machine': WashingMachine,
  car: Car, waves: Waves, tv: Tv, sun: Sun, bath: Bath, 'paw-print': PawPrint,
  dumbbell: Dumbbell, coffee: Coffee,
}

export default function AmenityIcon({ name, className = 'h-5 w-5' }) {
  const Icon = ICONS[name] || Sparkles
  return <Icon className={className} />
}
