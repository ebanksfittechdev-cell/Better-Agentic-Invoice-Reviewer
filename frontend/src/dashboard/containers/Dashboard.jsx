import useDashboard from '../state/useDashboard.js'
import Chats from '../components/Chats.jsx'
import Composer from '../components/Composer.jsx'
import SidebarToggle from '../components/SidebarToggle.jsx'
import Thread from '../components/Thread.jsx'
import '../styles/index.css'

// The only file that reads Dashboard state. Lays out the components and passes props down.
export default function Dashboard() {
  const d = useDashboard()

  return (
    <section className="chatbox">
      <div className="chat-main">
        <div className="chat-topbar">
          <SidebarToggle open={d.sidebarOpen} onClick={d.toggleSidebar} />
        </div>

        <Thread messages={d.messages} pending={d.pending} loading={d.loadingHistory} onPick={d.send} />

        <Composer
          value={d.input}
          onChange={d.setInput}
          onSend={() => d.send()}
          disabled={d.pending || d.loadingHistory}
        />
      </div>

      {d.sidebarOpen && (
        <Chats
          chats={d.chats}
          activeId={d.activeId}
          loading={d.listLoading}
          error={d.listError}
          disabled={d.pending}
          onNewChat={d.newChat}
          onOpen={d.openChat}
          onDelete={d.deleteChat}
          onClose={d.toggleSidebar}
        />
      )}
    </section>
  )
}
