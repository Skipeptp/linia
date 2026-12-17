import Students from './pages/Students'
import Tutors from './pages/Tutors'
import { useOutletContext } from 'react-router-dom'
import type { User } from './types/user'
import { createBrowserRouter, Navigate } from 'react-router-dom'
import Layout from './components/layout/Layout'
import Login from './pages/Login'
import Register from './pages/Register'
import Profile from './pages/Profile'
import Schedule from "./pages/Schedule"
import Classroom from "./pages/Classroom"
import Materials from "./pages/Materials"
import KnowledgeBase from "./pages/KnowledgeBase"
import Homeworks from "./pages/Homeworks"
import Subscriptions from "./pages/Subscriptions"
import Notifications from "./pages/Notifications"
import History from "./pages/History"
import DirectChat from "./pages/DirectChat"
import Analytics from "./pages/Analytics"

function ConnectionsRoute() {
  const user = useOutletContext<User>()
  return user.role === 'tutor' ? <Students /> : <Tutors />
}

export const router = createBrowserRouter([
  { path: '/login', element: <Login /> },
  { path: '/register', element: <Register /> },
  { element: <Layout />, children: [
    { index: true, element: <Navigate to="/schedule" replace /> },
    { path: "/schedule", element: <Schedule /> },
    { path: "/lessons/:lessonId", element: <Classroom /> },
    { path: "/lessons/:lessonId/materials", element: <Materials /> },
    { path: "/library", element: <KnowledgeBase /> },
    { path: "/homeworks", element: <Homeworks /> },
    { path: "/subscriptions", element: <Subscriptions /> },
    { path: "/notifications", element: <Notifications /> },
    { path: "/connections", element: <ConnectionsRoute /> },
    { path: "/history", element: <History /> },
    { path: "/chat/:userId?", element: <DirectChat /> },
    { path: "/analytics", element: <Analytics /> },
    { path: '/profile', element: <Profile /> },
    { path: '*', element: <main className="panel"><h1>Страница не найдена</h1></main> },
  ] },
])
