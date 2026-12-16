/*
 * OpenShift restricted-v2 sets no_new_privs, so the setgid utempter helper
 * cannot escalate and always fails. tlog treats that as fatal
 * ("Failed setting up the I/O tap"), so Jupyter/code-server terminals exit
 * with EOF right after open.
 *
 * LD_PRELOAD this stub so libutempter succeeds without touching utmp.
 * Return convention (libutempter): 0 = failure, non-zero = success.
 */
int utempter_add_record(int master_fd, const char *host)
{
    (void)master_fd;
    (void)host;
    return 1;
}

int utempter_remove_record(int master_fd)
{
    (void)master_fd;
    return 1;
}
