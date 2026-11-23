import { useEffect, useState } from "react";

import {
  addTicketComment,
  claimTicket,
  createTicket,
  getTicketComments,
  getTicketMetrics,
  getTicketOptions,
  getTickets,
  updateTicket,
} from "../services/api.js";

const ROLE_PAGES = {
  User: [
    { id: "tickets", label: "My requests" },
    { id: "new", label: "New request" },
  ],
  Technician: [{ id: "tickets", label: "Ticket queue" }],
  Manager: [
    { id: "overview", label: "Overview" },
    { id: "tickets", label: "All tickets" },
  ],
};

const ROLE_COPY = {
  User: {
    eyebrow: "REQUESTER PORTAL",
    title: "Get the help you need.",
    description: "Submit an IT request and follow its progress from one place.",
  },
  Technician: {
    eyebrow: "TECHNICIAN WORKSPACE",
    title: "Support the team.",
    description: "Pick up unassigned work and keep requesters informed as you resolve it.",
  },
  Manager: {
    eyebrow: "MANAGER CONSOLE",
    title: "Help desk overview.",
    description: "Review incoming work, assign technicians, and track service progress.",
  },
};
const PRIORITIES = ["Low", "Medium", "High"];
const EMPTY_TICKET_FILTERS = {
  search: "",
  status: "",
  priority: "",
  category: "",
  assignee: "",
};

function formatDate(value) {
  return new Date(value).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function TicketConversation({ ticketId }) {
  const [comments, setComments] = useState([]);
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    let active = true;
    getTicketComments(ticketId)
      .then((result) => {
        if (active) setComments(result.comments);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });

    return () => {
      active = false;
    };
  }, [ticketId]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);
    try {
      const result = await addTicketComment(ticketId, text);
      setComments((current) => [...current, result.comment]);
      setText("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="ticket-conversation" aria-label="Ticket conversation">
      <h4>Conversation</h4>
      {isLoading ? (
        <p className="conversation-empty" role="status">Loading updates...</p>
      ) : comments.length === 0 ? (
        <p className="conversation-empty">No updates yet. Add the first message.</p>
      ) : (
        <ol className="conversation-list">
          {comments.map((comment) => (
            <li className="conversation-message" key={comment.id}>
              <div className="conversation-message-heading">
                <strong>{comment.author}</strong>
                <span>{comment.role} · {formatDate(comment.createdAt)}</span>
              </div>
              <p>{comment.text}</p>
            </li>
          ))}
        </ol>
      )}
      <form className="conversation-form" onSubmit={handleSubmit}>
        <label>
          Add an update
          <textarea
            maxLength="2000"
            onChange={(event) => setText(event.target.value)}
            required
            rows="3"
            value={text}
          />
        </label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="secondary-button" disabled={isSubmitting || !text.trim()} type="submit">
          {isSubmitting ? "Posting..." : "Post update"}
        </button>
      </form>
    </section>
  );
}

function TicketFilters({
  draft,
  setDraft,
  statuses,
  categories,
  technicians,
  user,
  onApply,
  onClear,
}) {
  function updateField(event) {
    const { name, value } = event.target;
    setDraft((current) => ({ ...current, [name]: value }));
  }

  return (
    <form className="ticket-filters" onSubmit={onApply}>
      <label>
        Search tickets
        <input
          maxLength="100"
          name="search"
          onChange={updateField}
          placeholder="Search title or description"
          value={draft.search}
        />
      </label>
      <label>
        Status
        <select name="status" onChange={updateField} value={draft.status}>
          <option value="">All statuses</option>
          {statuses.map((status) => <option key={status} value={status}>{status}</option>)}
        </select>
      </label>
      <label>
        Priority
        <select name="priority" onChange={updateField} value={draft.priority}>
          <option value="">All priorities</option>
          {PRIORITIES.map((priority) => (
            <option key={priority} value={priority}>{priority}</option>
          ))}
        </select>
      </label>
      <label>
        Category
        <select name="category" onChange={updateField} value={draft.category}>
          <option value="">All categories</option>
          {categories.map((category) => (
            <option key={category.id} value={category.name}>{category.name}</option>
          ))}
        </select>
      </label>
      {user.role !== "User" && (
        <label>
          Assignee
          <select name="assignee" onChange={updateField} value={draft.assignee}>
            <option value="">All assignees</option>
            <option value="unassigned">Unassigned</option>
            {user.role === "Technician" ? (
              <option value="mine">Assigned to me</option>
            ) : technicians.map((technician) => (
              <option key={technician.id} value={technician.id}>{technician.name}</option>
            ))}
          </select>
        </label>
      )}
      <div className="ticket-filter-actions">
        <button className="primary-button compact-button" type="submit">Apply filters</button>
        <button className="secondary-button compact-button" onClick={onClear} type="button">
          Clear
        </button>
      </div>
    </form>
  );
}

function MetricBreakdown({ title, items, labelField }) {
  const maxCount = Math.max(1, ...items.map((item) => item.count));

  return (
    <section className="workspace-card metric-breakdown" aria-label={title}>
      <h3>{title}</h3>
      {items.length === 0 ? (
        <p className="metric-empty">No tickets yet.</p>
      ) : (
        <ul>
          {items.map((item) => (
            <li key={item[labelField]}>
              <div className="metric-row-label">
                <span>{item[labelField]}</span>
                <strong>{item.count}</strong>
              </div>
              <div className="metric-bar" aria-hidden="true">
                <span style={{ width: `${(item.count / maxCount) * 100}%` }} />
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function TicketList({
  tickets,
  options,
  user,
  onClaim,
  onUpdate,
  busyTicketId,
  activeCommentTicketId,
  onToggleComments,
}) {
  if (tickets.length === 0) {
    return (
      <div className="empty-state">
        <span className="empty-icon" aria-hidden="true">✓</span>
        <h2>{user.role === "User" ? "No requests yet" : "You're all caught up"}</h2>
        <p>
          {user.role === "User"
            ? "When you submit a request, it will appear here."
            : "New requests will show up here when they need support."}
        </p>
      </div>
    );
  }

  return (
    <div className="ticket-list">
      {tickets.map((ticket) => {
        const isBusy = busyTicketId === ticket.id;
        return (
          <article className="ticket-card" key={ticket.id}>
            <div className="ticket-card-main">
              <div className="ticket-card-heading">
                <span className="ticket-number">REQ-{ticket.id}</span>
                <span className={`ticket-status status-${ticket.status.toLowerCase().replaceAll(" ", "-")}`}>
                  {ticket.status}
                </span>
                <span className={`ticket-priority priority-${ticket.priority.toLowerCase()}`}>
                  {ticket.priority}
                </span>
              </div>
              <h3>{ticket.title}</h3>
              <p className="ticket-description">{ticket.description}</p>
              <div className="ticket-metadata">
                <span>{ticket.category}{ticket.subcategory ? ` · ${ticket.subcategory}` : ""}</span>
                <span>Opened {formatDate(ticket.createdAt)}</span>
                {user.role !== "User" && <span>Requested by {ticket.requester}</span>}
                {user.role === "Manager" && (
                  <span>{ticket.assignee ? `Assigned to ${ticket.assignee}` : "Unassigned"}</span>
                )}
              </div>
              <button
                aria-controls={`ticket-conversation-${ticket.id}`}
                aria-expanded={activeCommentTicketId === ticket.id}
                className="text-button conversation-toggle"
                onClick={() => onToggleComments(ticket.id)}
                type="button"
              >
                {activeCommentTicketId === ticket.id ? "Hide conversation" : "View conversation"}
              </button>
              {activeCommentTicketId === ticket.id && (
                <div id={`ticket-conversation-${ticket.id}`}>
                  <TicketConversation ticketId={ticket.id} />
                </div>
              )}
            </div>

            {user.role === "Technician" && (
              <div className="ticket-actions">
                {ticket.assignedTo === null ? (
                  <button
                    className="primary-button compact-button"
                    disabled={isBusy}
                    onClick={() => onClaim(ticket)}
                    type="button"
                  >
                    {isBusy ? "Claiming..." : "Claim ticket"}
                  </button>
                ) : (
                  <>
                    <label className="inline-control">
                      Update status
                      <select
                        disabled={isBusy}
                        onChange={(event) => onUpdate(ticket, { status: event.target.value })}
                        value={ticket.status}
                      >
                        {options.statuses.map((status) => (
                          <option key={status} value={status}>{status}</option>
                        ))}
                      </select>
                    </label>
                    {isBusy && <span className="saving-label">Saving...</span>}
                  </>
                )}
              </div>
            )}

            {user.role === "Manager" && (
              <div className="ticket-actions manager-actions">
                <label className="inline-control">
                  Assign technician
                  <select
                    disabled={isBusy}
                    onChange={(event) =>
                      onUpdate(ticket, {
                        assignedTo: event.target.value ? Number(event.target.value) : null,
                      })
                    }
                    value={ticket.assignedTo ?? ""}
                  >
                    <option value="">Unassigned</option>
                    {options.technicians.map((technician) => (
                      <option key={technician.id} value={technician.id}>{technician.name}</option>
                    ))}
                  </select>
                </label>
                <label className="inline-control">
                  Update status
                  <select
                    disabled={isBusy}
                    onChange={(event) => onUpdate(ticket, { status: event.target.value })}
                    value={ticket.status}
                  >
                    {options.statuses.map((status) => (
                      <option key={status} value={status}>{status}</option>
                    ))}
                  </select>
                </label>
                {isBusy && <span className="saving-label">Saving...</span>}
              </div>
            )}
          </article>
        );
      })}
    </div>
  );
}

function NewTicketForm({ categories, onSubmit, isSubmitting }) {
  const [values, setValues] = useState({
    title: "",
    description: "",
    categoryId: "",
    subcategoryId: "",
    priority: "Medium",
  });
  const [error, setError] = useState("");
  const selectedCategory = categories.find(
    (category) => String(category.id) === values.categoryId,
  );

  function updateField(event) {
    const { name, value } = event.target;
    setValues((current) => ({
      ...current,
      [name]: value,
      ...(name === "categoryId" ? { subcategoryId: "" } : {}),
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    try {
      await onSubmit({
        title: values.title,
        description: values.description,
        categoryId: Number(values.categoryId),
        subcategoryId: values.subcategoryId ? Number(values.subcategoryId) : null,
        priority: values.priority,
      });
      setValues({
        title: "",
        description: "",
        categoryId: "",
        subcategoryId: "",
        priority: "Medium",
      });
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <section className="workspace-card form-panel">
      <div className="panel-heading">
        <p className="eyebrow">NEW REQUEST</p>
        <h2>Tell us what you need</h2>
        <p>Include enough detail so the support team can get started.</p>
      </div>
      <form className="ticket-form" onSubmit={handleSubmit}>
        <label>
          Request title
          <input
            maxLength="200"
            name="title"
            onChange={updateField}
            placeholder="For example, Can't connect to Wi-Fi"
            required
            value={values.title}
          />
        </label>
        <div className="form-row">
          <label>
            Category
            <select name="categoryId" onChange={updateField} required value={values.categoryId}>
              <option value="">Choose a category</option>
              {categories.map((category) => (
                <option key={category.id} value={category.id}>{category.name}</option>
              ))}
            </select>
          </label>
          <label>
            Priority
            <select name="priority" onChange={updateField} required value={values.priority}>
              {PRIORITIES.map((priority) => (
                <option key={priority} value={priority}>{priority}</option>
              ))}
            </select>
          </label>
        </div>
        {selectedCategory?.subcategories.length > 0 && (
          <label>
            Subcategory
            <select
              name="subcategoryId"
              onChange={updateField}
              value={values.subcategoryId}
            >
              <option value="">Choose a subcategory</option>
              {selectedCategory.subcategories.map((subcategory) => (
                <option key={subcategory.id} value={subcategory.id}>{subcategory.name}</option>
              ))}
            </select>
          </label>
        )}
        <label>
          Description
          <textarea
            name="description"
            onChange={updateField}
            placeholder="Describe the issue, when it started, and any steps you've tried."
            required
            rows="6"
            value={values.description}
          />
        </label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="primary-button submit-button" disabled={isSubmitting} type="submit">
          {isSubmitting ? "Submitting..." : "Submit request"}
        </button>
      </form>
    </section>
  );
}

export default function Workspace({ user }) {
  const [page, setPage] = useState(user.role === "Manager" ? "overview" : "tickets");
  const [tickets, setTickets] = useState([]);
  const [options, setOptions] = useState({ categories: [], statuses: [], technicians: [] });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busyTicketId, setBusyTicketId] = useState(null);
  const [activeCommentTicketId, setActiveCommentTicketId] = useState(null);
  const [filterDraft, setFilterDraft] = useState(EMPTY_TICKET_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_TICKET_FILTERS);
  const [metrics, setMetrics] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const rolePages = ROLE_PAGES[user.role] || ROLE_PAGES.User;
  const copy = ROLE_COPY[user.role] || ROLE_COPY.User;
  async function refreshWorkspace(filters = appliedFilters) {
    setError("");
    const ticketResult = await getTickets(filters);
    setTickets(ticketResult.tickets);
  }

  async function refreshManagerMetrics() {
    if (user.role === "Manager") {
      setMetrics(await getTicketMetrics());
    }
  }

  useEffect(() => {
    let active = true;
    Promise.all([getTickets(), getTicketOptions()])
      .then(([ticketResult, optionResult]) => {
        if (!active) return;
        setTickets(ticketResult.tickets);
        setOptions(optionResult);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });

    if (user.role === "Manager") {
      getTicketMetrics()
        .then((result) => {
          if (active) setMetrics(result);
        })
        .catch((requestError) => {
          if (active) setError(requestError.message);
        });
    }

    return () => {
      active = false;
    };
  }, [user.role]);

  async function applyTicketFilters(event) {
    event.preventDefault();
    setAppliedFilters(filterDraft);
    try {
      await refreshWorkspace(filterDraft);
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  async function clearTicketFilters() {
    setFilterDraft(EMPTY_TICKET_FILTERS);
    setAppliedFilters(EMPTY_TICKET_FILTERS);
    try {
      await refreshWorkspace(EMPTY_TICKET_FILTERS);
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  async function handleCreate(ticket) {
    setIsSubmitting(true);
    setNotice("");
    try {
      await createTicket(ticket);
      setFilterDraft(EMPTY_TICKET_FILTERS);
      setAppliedFilters(EMPTY_TICKET_FILTERS);
      await refreshWorkspace(EMPTY_TICKET_FILTERS);
      setPage("tickets");
      setNotice("Your request has been submitted.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleClaim(ticket) {
    setBusyTicketId(ticket.id);
    setError("");
    try {
      await claimTicket(ticket.id);
      await refreshWorkspace();
      setNotice(`REQ-${ticket.id} is now assigned to you.`);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusyTicketId(null);
    }
  }

  async function handleUpdate(ticket, changes) {
    setBusyTicketId(ticket.id);
    setError("");
    setNotice("");
    try {
      await updateTicket(ticket.id, changes);
      await refreshWorkspace();
      await refreshManagerMetrics();
      setNotice(`REQ-${ticket.id} has been updated.`);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusyTicketId(null);
    }
  }

  return (
    <div className="workspace">
      <section className="workspace-hero">
        <div>
          <p className="eyebrow">{copy.eyebrow}</p>
          <h1>{copy.title}</h1>
          <p>{copy.description}</p>
        </div>
        <div className="workspace-user">
          <span className="user-avatar" aria-hidden="true">
            {user.firstName.slice(0, 1)}{user.lastName.slice(0, 1)}
          </span>
          <span><strong>{user.firstName} {user.lastName}</strong><small>{user.email}</small></span>
        </div>
      </section>

      <nav className="workspace-nav" aria-label="Workspace pages">
        {rolePages.map((item) => (
          <button
            aria-current={page === item.id ? "page" : undefined}
            className={page === item.id ? "workspace-nav-link is-active" : "workspace-nav-link"}
            key={item.id}
            onClick={() => { setPage(item.id); setNotice(""); }}
            type="button"
          >
            {item.label}
          </button>
        ))}
        {user.role === "User" && (
          <button
            className="primary-button compact-button workspace-nav-action"
            onClick={() => { setPage("new"); setNotice(""); }}
            type="button"
          >
            + New request
          </button>
        )}
      </nav>

      {error && <p className="workspace-alert" role="alert">{error}</p>}
      {notice && <p className="workspace-notice" role="status">{notice}</p>}

      {isLoading ? (
        <div className="workspace-card workspace-loading" role="status">Loading your ticket workspace...</div>
      ) : page === "new" && user.role === "User" ? (
        <NewTicketForm categories={options.categories} isSubmitting={isSubmitting} onSubmit={handleCreate} />
      ) : page === "overview" && user.role === "Manager" ? (
        <>
          <div className="stat-grid">
            <article className="stat-card">
              <span>Total tickets</span>
              <strong>{metrics ? metrics.total : "—"}</strong>
            </article>
            <article className="stat-card">
              <span>Active queue</span>
              <strong>
                {metrics ? metrics.open + metrics.inProgress + metrics.waiting : "—"}
              </strong>
            </article>
            <article className="stat-card">
              <span>Unassigned active</span>
              <strong>{metrics ? metrics.unassigned : "—"}</strong>
            </article>
            <article className="stat-card">
              <span>Avg. resolution</span>
              <strong>
                {metrics
                  ? metrics.averageResolutionHours === null
                    ? "—"
                    : `${metrics.averageResolutionHours} hrs`
                  : "—"}
              </strong>
            </article>
          </div>
          {metrics ? (
            <div className="metrics-grid">
              <MetricBreakdown
                items={metrics.byPriority}
                labelField="priority"
                title="Tickets by priority"
              />
              <MetricBreakdown
                items={metrics.byCategory}
                labelField="category"
                title="Tickets by category"
              />
            </div>
          ) : (
            <p className="metric-empty" role="status">Ticket metrics are unavailable.</p>
          )}
          <section className="workspace-section">
            <div className="section-heading">
              <div><p className="eyebrow">LATEST ACTIVITY</p><h2>Recent tickets</h2></div>
              <button className="text-button" onClick={() => setPage("tickets")} type="button">View all tickets &rarr;</button>
            </div>
            <TicketList
              activeCommentTicketId={activeCommentTicketId}
              busyTicketId={busyTicketId}
              onClaim={handleClaim}
              onToggleComments={(ticketId) =>
                setActiveCommentTicketId((current) => current === ticketId ? null : ticketId)
              }
              onUpdate={handleUpdate}
              options={options}
              tickets={tickets.slice(0, 5)}
              user={user}
            />
          </section>
        </>
      ) : (
        <section className="workspace-section">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{user.role === "User" ? "YOUR SUPPORT HISTORY" : "WORK QUEUE"}</p>
              <h2>{user.role === "User" ? "Your requests" : user.role === "Manager" ? "All tickets" : "Tickets for your team"}</h2>
            </div>
            <span className="ticket-count">{tickets.length} {tickets.length === 1 ? "ticket" : "tickets"}</span>
          </div>
          <TicketFilters
            categories={options.categories}
            draft={filterDraft}
            onApply={applyTicketFilters}
            onClear={clearTicketFilters}
            setDraft={setFilterDraft}
            statuses={options.statuses}
            technicians={options.technicians}
            user={user}
          />
          <TicketList
            activeCommentTicketId={activeCommentTicketId}
            busyTicketId={busyTicketId}
            onClaim={handleClaim}
            onToggleComments={(ticketId) =>
              setActiveCommentTicketId((current) => current === ticketId ? null : ticketId)
            }
            onUpdate={handleUpdate}
            options={options}
            tickets={tickets}
            user={user}
          />
        </section>
      )}
    </div>
  );
}
