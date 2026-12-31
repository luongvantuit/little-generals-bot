import { ImageOff } from "lucide-react"
import { useEffect, useState } from "react"

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { ask } from "@/lib/bridge"

const STAMP = /^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)/

function taken(name: string) {
  const [, year, month, day, hour, minute] = STAMP.exec(name) ?? []
  return year
    ? `${day}/${month}/${year}, ${hour}:${minute}`
    : "Taken after each run"
}

export function LastPhoto({ name }: { name: string }) {
  const [picture, setPicture] = useState("")

  useEffect(() => {
    let current = true
    if (name) {
      ask((bridge) => bridge.photo(name))
        .then((data) => current && setPicture(data))
        .catch(() => current && setPicture(""))
    }
    return () => {
      current = false
    }
  }, [name])

  return (
    <Card className="min-h-0">
      <CardHeader>
        <CardTitle>Last screen</CardTitle>
        <CardDescription>{taken(name)}</CardDescription>
      </CardHeader>
      <CardContent className="relative min-h-0 flex-1">
        {picture ? (
          <img
            src={`data:image/png;base64,${picture}`}
            alt="Last photo of the emulator"
            className="absolute inset-x-4 inset-y-0 h-full w-[calc(100%-2rem)] rounded-lg object-contain object-top"
          />
        ) : (
          <div className="grid h-full place-content-center justify-items-center gap-2 rounded-lg bg-muted text-sm text-muted-foreground">
            <ImageOff className="size-5" />
            No photo yet
          </div>
        )}
      </CardContent>
    </Card>
  )
}
