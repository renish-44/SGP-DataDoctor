import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { CheckCircle, Eye, Search, ShieldOff, Trash2, UserCheck, X } from "lucide-react";
import api from "../../services/api";

export default function UserManagement() {
  const [users, setUsers] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [loading, setLoading] = useState(true);

  const [q, setQ] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [sortOrder, setSortOrder] = useState("desc");

  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const loadUsers = async (targetPage = page) => {
    setLoading(true);
    try {
      const params = { page: targetPage, limit: 12, sort_by: sortBy, sort_order: sortOrder };
      if (q.trim()) params.q = q.trim();
      if (statusFilter) params.status = statusFilter;
      if (dateFrom) params.date_from = dateFrom;
      if (dateTo) params.date_to = dateTo;
      const res = await api.get("/api/admin/users", { params });
      setUsers(res.data.items || []);
      setTotal(res.data.total || 0);
      setPages(res.data.pages || 1);
    } catch {
      toast.error("Failed to load users.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUsers(page);
  }, [page, statusFilter, sortBy, sortOrder, dateFrom, dateTo]);

  const openUserDetail = async (userId) => {
    setDetailLoading(true);
    try {
      const res = await api.get(`/api/admin/users/${userId}`);
      setDetail(res.data);
    } catch {
      toast.error("Failed to fetch user details.");
    } finally {
      setDetailLoading(false);
    }
  };

  const toggleStatus = async (u) => {
    const next = u.account_status === "active" ? "inactive" : "active";
    if (!window.confirm(`${next === "inactive" ? "Deactivate" : "Activate"} account '${u.email}'?`)) return;
    try {
      await api.patch(`/api/admin/users/${u.id}/status`, { account_status: next });
      toast.success(`Account ${next}.`);
      loadUsers(page);
      if (detail?.user?.id === u.id) openUserDetail(u.id);
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Could not update user status.");
    }
  };

  const handleDelete = async (u) => {
    if (!window.confirm(`Permanently delete '${u.email}' and all of their datasets? This cannot be undone.`)) return;
    try {
      await api.delete(`/api/admin/users/${u.id}`);
      toast.success("User deleted.");
      if (detail?.user?.id === u.id) setDetail(null);
      loadUsers(page);
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Failed to delete user.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Search & Filters */}
      <div className="card-surface p-4 grid grid-cols-1 gap-3 md:grid-cols-6 items-end">
        <div className="md:col-span-2">
          <label className="text-xs font-semibold text-slate-500">Search Name or Email</label>
          <div className="relative mt-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  setPage(1);
                  loadUsers(1);
                }
              }}
              placeholder="Search users..."
              className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 pl-9 pr-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="text-xs font-semibold text-slate-500">Status</label>
          <select
            value={statusFilter}
            onChange={(e) => {
              setPage(1);
              setStatusFilter(e.target.value);
            }}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">All Statuses</option>
            <option value="active">Active</option>
            <option value="inactive">Inactive</option>
          </select>
        </div>

        <div>
          <label className="text-xs font-semibold text-slate-500">Registered From</label>
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => {
              setPage(1);
              setDateFrom(e.target.value);
            }}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          />
        </div>

        <div>
          <label className="text-xs font-semibold text-slate-500">Registered To</label>
          <input
            type="date"
            value={dateTo}
            onChange={(e) => {
              setPage(1);
              setDateTo(e.target.value);
            }}
            className="mt-1 w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          />
        </div>

        <div className="flex gap-2">
          <select
            value={`${sortBy}:${sortOrder}`}
            onChange={(e) => {
              const [sb, so] = e.target.value.split(":");
              setSortBy(sb);
              setSortOrder(so);
            }}
            className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-2.5 py-2 text-sm"
          >
            <option value="created_at:desc">Newest First</option>
            <option value="created_at:asc">Oldest First</option>
            <option value="name:asc">Name A–Z</option>
            <option value="last_login:desc">Recent Login</option>
          </select>
          <button
            onClick={() => {
              setPage(1);
              loadUsers(1);
            }}
            className="rounded-xl bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            Go
          </button>
        </div>
      </div>

      {/* User Table */}
      <div className="card-surface overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-400">Loading users...</div>
        ) : users.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-400">No users matched the selected filters.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-sm">
              <thead className="bg-slate-50 dark:bg-slate-800">
                <tr>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">User ID</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Full Name</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Email</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Role</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Registration Date</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Last Login</th>
                  <th className="px-4 py-3 text-left text-xs uppercase text-slate-500">Account Status</th>
                  <th className="px-4 py-3 text-right text-xs uppercase text-slate-500">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3 font-mono text-xs text-slate-500">{u.id.slice(-8)}</td>
                    <td className="px-4 py-3 font-semibold text-[#101B35] dark:text-white">{u.name}</td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-300">{u.email}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-lg px-2 py-0.5 text-xs font-bold uppercase ${
                          u.role === "admin"
                            ? "bg-blue-100 text-[#2563EB]"
                            : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300"
                        }`}
                      >
                        {u.role}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {u.created_at ? new Date(u.created_at).toLocaleDateString() : "—"}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {u.last_login ? new Date(u.last_login).toLocaleString() : "Never"}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-bold uppercase ${
                          u.account_status === "active"
                            ? "bg-green-100 text-[#16A34A]"
                            : "bg-red-100 text-[#DC2626]"
                        }`}
                      >
                        {u.account_status}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => openUserDetail(u.id)}
                          title="View Details"
                          className="rounded-lg p-1.5 text-[#2563EB] hover:bg-blue-50 dark:hover:bg-blue-950/40"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        {u.role !== "admin" && (
                          <>
                            <button
                              onClick={() => toggleStatus(u)}
                              title={u.account_status === "active" ? "Deactivate User" : "Activate User"}
                              className={`rounded-lg p-1.5 ${
                                u.account_status === "active"
                                  ? "text-[#F59E0B] hover:bg-amber-50"
                                  : "text-[#16A34A] hover:bg-green-50"
                              }`}
                            >
                              {u.account_status === "active" ? (
                                <ShieldOff className="h-4 w-4" />
                              ) : (
                                <UserCheck className="h-4 w-4" />
                              )}
                            </button>
                            <button
                              onClick={() => handleDelete(u)}
                              title="Delete User"
                              className="rounded-lg p-1.5 text-[#DC2626] hover:bg-red-50"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        <div className="flex items-center justify-between border-t border-slate-200 dark:border-slate-800 px-4 py-3 text-xs text-slate-500">
          <span>
            Showing page {page} of {pages} ({total} total users)
          </span>
          <div className="flex gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1 disabled:opacity-40"
            >
              Previous
            </button>
            <button
              disabled={page >= pages}
              onClick={() => setPage((p) => p + 1)}
              className="rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {/* User Details Modal */}
      {(detail || detailLoading) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4">
          <div className="w-full max-w-3xl max-h-[85vh] overflow-y-auto rounded-2xl bg-white dark:bg-slate-900 p-6 shadow-2xl border border-slate-200 dark:border-slate-800 space-y-5">
            {detailLoading ? (
              <p className="text-center text-sm text-slate-500 py-10">Loading user profile...</p>
            ) : (
              <>
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="text-lg font-bold text-[#101B35] dark:text-white">{detail.user.name}</h3>
                    <p className="text-xs text-slate-500">
                      {detail.user.email} &bull; ID: {detail.user.id} &bull; Role: {detail.user.role}
                    </p>
                  </div>
                  <button
                    onClick={() => setDetail(null)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
                  <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
                    <p className="text-xs text-slate-500">Uploaded Datasets</p>
                    <p className="text-lg font-bold">{detail.user.datasets_count}</p>
                  </div>
                  <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
                    <p className="text-xs text-slate-500">Analyses</p>
                    <p className="text-lg font-bold">{detail.user.analyses_count}</p>
                  </div>
                  <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
                    <p className="text-xs text-slate-500">Cleaning Ops</p>
                    <p className="text-lg font-bold">{detail.user.cleanings_count}</p>
                  </div>
                  <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3">
                    <p className="text-xs text-slate-500">Reports</p>
                    <p className="text-lg font-bold">{detail.user.reports_count}</p>
                  </div>
                </div>

                <div>
                  <h4 className="text-xs font-bold uppercase text-slate-500 mb-2">Recent Activity History</h4>
                  <div className="max-h-52 overflow-y-auto rounded-xl border border-slate-200 dark:border-slate-800 divide-y divide-slate-100 dark:divide-slate-800 text-xs">
                    {detail.activities?.length ? (
                      detail.activities.map((a) => (
                        <div key={a.id} className="px-3 py-2 flex items-center justify-between gap-2">
                          <div>
                            <span className="font-bold text-[#2563EB] mr-2">{a.action}</span>
                            <span>{a.description}</span>
                          </div>
                          <span className="text-slate-400 shrink-0">{new Date(a.timestamp).toLocaleString()}</span>
                        </div>
                      ))
                    ) : (
                      <p className="p-4 text-center text-slate-400">No activity recorded.</p>
                    )}
                  </div>
                </div>

                <div>
                  <h4 className="text-xs font-bold uppercase text-slate-500 mb-2">Recent Login Events</h4>
                  <div className="max-h-40 overflow-y-auto rounded-xl border border-slate-200 dark:border-slate-800 divide-y divide-slate-100 dark:divide-slate-800 text-xs">
                    {detail.login_logs?.length ? (
                      detail.login_logs.map((l) => (
                        <div key={l.id} className="px-3 py-2 flex items-center justify-between gap-2">
                          <span>
                            <strong>{l.status.toUpperCase()}</strong> &bull; {l.browser} ({l.device})
                          </span>
                          <span className="text-slate-400">{new Date(l.timestamp).toLocaleString()}</span>
                        </div>
                      ))
                    ) : (
                      <p className="p-4 text-center text-slate-400">No login events recorded.</p>
                    )}
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
