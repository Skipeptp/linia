import type { Role } from './user'
export type Point = [number, number]
export type Kind = 'pencil' | 'marker' | 'line' | 'arrow' | 'rect' | 'circle' | 'text' | 'image'
export type Background = 'blank' | 'grid' | 'lines' | 'dots'
export type Element = { id: string; kind: Kind; points: Point[]; color: string; width: number;
  text?: string; file_id?: number; page?: number }
export type BoardState = { revision: number; background: Background; elements: Element[] }
export type LessonMessage = { id: number; sender_id: number; text: string; created_at: string }
export type Participant = { id: number; name: string; role: Role; avatar_url: string | null }
export type Snapshot = BoardState & { chat: LessonMessage[]; participants: Participant[]; ice_servers?: RTCIceServer[] }
export type FileInfo = { id: number; name: string; mime: string; pages: number | null; url: string }
export type Material = { id: number; kind: 'file' | 'image' | 'note' | 'link'; title: string; text: string; tags: string[]; file: FileInfo | null }
export type BoardChange =
  | { action: 'add' | 'update'; element: Element }
  | { action: 'remove'; element_id: string }
  | { action: 'undo' | 'redo' | 'clear' }
  | { action: 'background'; background: Background }
export type RoomEvent =
  | RtcEvent
  | (Snapshot & { type: 'snapshot' })
  | (BoardState & { type: 'board.state'; op_id: string })
  | { type: 'chat.message'; op_id: string; message: LessonMessage }
  | { type: 'error'; op_id?: string; detail: string }

export type RtcSignal = { description: RTCSessionDescriptionInit } | { candidate: RTCIceCandidateInit }
  | { mic: boolean } | { ready: true }
export type RtcEvent = { type: 'rtc'; call_id?: string; signal: RtcSignal; sender_id: number }
