import { useEffect, useState } from "react";
import api from "../services/api";

/**
 * ProjectsPage
 *
 * Responsibilities:
 *   - List all projects; allow creating a new project.
 *   - On project click: fetch and display that project's tasks.
 *   - Allow creating a task under the selected project.
 *   - Allow updating a task's status via a select + button.
 *
 * Rules:
 *   - No business logic. All validation and transition rules live in backend.
 *   - Backend error messages are surfaced directly to the user.
 *   - Status dropdown is populated from the fixed values known to the API.
 *     Frontend does not validate or filter these — the backend enforces it.
 */

const STATUS_OPTIONS = ["TODO", "IN_PROGRESS", "DONE"];

export default function ProjectsPage() {
    // --- Project state ---
    const [projects, setProjects] = useState([]);
    const [projectName, setProjectName] = useState("");
    const [selectedProjectId, setSelectedProjectId] = useState(null);

    // --- Task state ---
    const [tasks, setTasks] = useState([]);
    const [taskTitle, setTaskTitle] = useState("");

    // --- Status update state ---
    const [statusUpdateId, setStatusUpdateId] = useState(null);
    const [newStatus, setNewStatus] = useState("");

    // --- Shared UI state ---
    const [error, setError] = useState(null);
    const [loading, setLoading] = useState(false);

    // Fetch all projects on mount.
    useEffect(() => {
        setLoading(true);
        api
            .get("/projects")
            .then((res) => setProjects(res.data))
            .catch(() => setError("Failed to load projects."))
            .finally(() => setLoading(false));
    }, []);

    // Fetch tasks whenever the selected project changes.
    useEffect(() => {
        if (selectedProjectId === null) return;
        setError(null);
        api
            .get(`/tasks/project/${selectedProjectId}`)
            .then((res) => setTasks(res.data))
            .catch(() => setError("Failed to load tasks."));
    }, [selectedProjectId]);

    function handleSelectProject(projectId) {
        setSelectedProjectId(projectId);
        setTasks([]);
        setTaskTitle("");
        setStatusUpdateId(null);
        setNewStatus("");
        setError(null);
    }

    // --- Create project ---
    function handleCreateProject(e) {
        e.preventDefault();
        setError(null);
        api
            .post("/projects", { name: projectName })
            .then((res) => {
                setProjects((prev) => [...prev, res.data]);
                setProjectName("");
            })
            .catch((err) => {
                setError(err.response?.data?.error ?? "Failed to create project.");
            });
    }

    // --- Create task ---
    function handleCreateTask(e) {
        e.preventDefault();
        setError(null);
        api
            .post("/tasks", { project_id: selectedProjectId, title: taskTitle })
            .then((res) => {
                setTasks((prev) => [...prev, res.data]);
                setTaskTitle("");
            })
            .catch((err) => {
                setError(err.response?.data?.error ?? "Failed to create task.");
            });
    }

    // --- Update task status ---
    function handleUpdateStatus(taskId) {
        setError(null);
        api
            .patch(`/tasks/${taskId}/status`, { status: newStatus })
            .then((res) => {
                setTasks((prev) =>
                    prev.map((t) => (t.id === res.data.id ? res.data : t))
                );
                setStatusUpdateId(null);
                setNewStatus("");
            })
            .catch((err) => {
                setError(err.response?.data?.error ?? "Failed to update status.");
            });
    }

    const selectedProject = projects.find((p) => p.id === selectedProjectId);

    return (
        <div style={{ maxWidth: 680, margin: "2rem auto", fontFamily: "sans-serif" }}>
            <h1>Smart Task Manager</h1>

            {/* ── Error banner ── */}
            {error && (
                <p style={{ color: "crimson", background: "#fff0f0", padding: "0.5rem 0.8rem", borderRadius: 4 }}>
                    {error}
                </p>
            )}

            {/* ── Create project form ── */}
            <section>
                <h2 style={{ fontSize: "1rem", marginBottom: "0.4rem" }}>New Project</h2>
                <form onSubmit={handleCreateProject}>
                    <input
                        type="text"
                        placeholder="Project name"
                        value={projectName}
                        onChange={(e) => setProjectName(e.target.value)}
                        style={{ padding: "0.4rem 0.6rem", marginRight: "0.5rem", width: 260 }}
                    />
                    <button type="submit" style={{ padding: "0.4rem 1rem" }}>
                        Create
                    </button>
                </form>
            </section>

            {/* ── Project list ── */}
            <section style={{ marginTop: "1.5rem" }}>
                <h2 style={{ fontSize: "1rem", marginBottom: "0.4rem" }}>Projects</h2>
                {loading ? (
                    <p>Loading…</p>
                ) : projects.length === 0 ? (
                    <p style={{ color: "#888" }}>No projects yet.</p>
                ) : (
                    <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
                        {projects.map((p) => (
                            <li
                                key={p.id}
                                onClick={() => handleSelectProject(p.id)}
                                style={{
                                    padding: "0.5rem 0.8rem",
                                    marginBottom: 4,
                                    cursor: "pointer",
                                    background: p.id === selectedProjectId ? "#e8f0fe" : "#f5f5f5",
                                    borderRadius: 4,
                                    borderLeft: p.id === selectedProjectId ? "3px solid #1a73e8" : "3px solid transparent",
                                }}
                            >
                                <strong>{p.name}</strong>
                                <span style={{ marginLeft: "0.8rem", color: "#aaa", fontSize: "0.8rem" }}>
                                    #{p.id}
                                </span>
                            </li>
                        ))}
                    </ul>
                )}
            </section>

            {/* ── Task panel (shown after selecting a project) ── */}
            {selectedProjectId !== null && (
                <section style={{ marginTop: "2rem" }}>
                    <h2 style={{ fontSize: "1rem", marginBottom: "0.4rem" }}>
                        Tasks — {selectedProject?.name}
                    </h2>

                    {/* Create task form */}
                    <form onSubmit={handleCreateTask} style={{ marginBottom: "1rem" }}>
                        <input
                            type="text"
                            placeholder="Task title"
                            value={taskTitle}
                            onChange={(e) => setTaskTitle(e.target.value)}
                            style={{ padding: "0.4rem 0.6rem", marginRight: "0.5rem", width: 260 }}
                        />
                        <button type="submit" style={{ padding: "0.4rem 1rem" }}>
                            Add Task
                        </button>
                    </form>

                    {/* Task list */}
                    {tasks.length === 0 ? (
                        <p style={{ color: "#888" }}>No tasks yet.</p>
                    ) : (
                        <ul style={{ listStyle: "none", padding: 0 }}>
                            {tasks.map((t) => (
                                <li
                                    key={t.id}
                                    style={{
                                        padding: "0.6rem 0.8rem",
                                        marginBottom: 6,
                                        background: "#fafafa",
                                        border: "1px solid #eee",
                                        borderRadius: 4,
                                    }}
                                >
                                    {/* Task summary line */}
                                    <div style={{ display: "flex", alignItems: "center", gap: "0.8rem" }}>
                                        <span style={{ color: "#aaa", fontSize: "0.8rem" }}>#{t.id}</span>
                                        <span style={{ flexGrow: 1 }}>{t.title}</span>
                                        <code style={{ fontSize: "0.8rem", color: "#555" }}>{t.status}</code>
                                        <button
                                            style={{ fontSize: "0.75rem", padding: "0.2rem 0.5rem" }}
                                            onClick={() => {
                                                setStatusUpdateId(t.id);
                                                setNewStatus(t.status);
                                                setError(null);
                                            }}
                                        >
                                            Change
                                        </button>
                                    </div>

                                    {/* Inline status update row */}
                                    {statusUpdateId === t.id && (
                                        <div style={{ marginTop: "0.5rem", display: "flex", gap: "0.5rem" }}>
                                            <select
                                                value={newStatus}
                                                onChange={(e) => setNewStatus(e.target.value)}
                                                style={{ padding: "0.3rem" }}
                                            >
                                                {STATUS_OPTIONS.map((s) => (
                                                    <option key={s} value={s}>{s}</option>
                                                ))}
                                            </select>
                                            <button
                                                style={{ padding: "0.3rem 0.8rem" }}
                                                onClick={() => handleUpdateStatus(t.id)}
                                            >
                                                Save
                                            </button>
                                            <button
                                                style={{ padding: "0.3rem 0.8rem", color: "#888" }}
                                                onClick={() => { setStatusUpdateId(null); setError(null); }}
                                            >
                                                Cancel
                                            </button>
                                        </div>
                                    )}
                                </li>
                            ))}
                        </ul>
                    )}
                </section>
            )}
        </div>
    );
}
