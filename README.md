# GitHub Copilot Flatpak

Unofficial Flatpak packaging for the [GitHub Copilot app](https://github.com/github/app).
The official Linux `.deb` package is downloaded and verified when the Flatpak
is installed.

## Build and install

Install Flatpak, flatpak-builder, and the GNOME 51 SDK and runtime from Flathub:

```sh
flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
flatpak install flathub org.gnome.Sdk//51 org.gnome.Platform//51
flatpak-builder --user --install --force-clean build-dir com.github.Copilot.yaml
flatpak run com.github.Copilot
```

The app can access your home directory to work with local repositories; review
the permissions before installing. It shares `~/.copilot` with a host-installed
Copilot CLI.

## Host commands and GitHub CLI

The app runs commands on the host, but this is disabled by default. To fix
`Portal call failed: org.freedesktop.DBus.Error.ServiceUnknown`, first fully
quit the app, then grant host command access and restart it:

```sh
flatpak override --user --talk-name=org.freedesktop.Flatpak com.github.Copilot
```

**This allows the app and processes it runs to execute commands outside the
sandbox with your normal user permissions.** Revoke access and restart with:

```sh
flatpak override --user --no-talk-name=org.freedesktop.Flatpak com.github.Copilot
```

The GitHub CLI (`gh`) is separate from the Copilot CLI and is not included in
this Flatpak. If the app reports it missing, [install GitHub CLI on the
host](https://github.com/cli/cli#installation), then check that it is available
to host commands and signed in:

```sh
flatpak run --command=flatpak-spawn com.github.Copilot --host gh --version
flatpak run --command=flatpak-spawn com.github.Copilot --host gh auth status
```

These checks require the host command permission above. If authentication is
needed, run `gh auth login` on the host, then restart the app.

## Updates

The scheduled GitHub Actions workflow runs flatpak-external-data-checker and
opens pull requests for new upstream releases. Enable Actions and allow it to
create pull requests in the repository settings. After an update is merged,
rebuild and publish the Flatpak repository for installed users to receive it
through Flatpak updates. The app's built-in package updater cannot update a
Flatpak from inside the sandbox.