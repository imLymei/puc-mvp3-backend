# NixOS: PyPI binary wheels (numpy/scipy/scikit-learn) link against libstdc++.so.6,
# which NixOS does not place in the default loader path — `uv run` fails with
# "libstdc++.so.6: cannot open shared object file". This shell exports the
# store's C++ runtime library so the pinned wheels import correctly.
# On non-NixOS systems it is a no-op; plain uv/venv works there.
{ pkgs ? import <nixpkgs> { } }:

pkgs.mkShell {
  packages = with pkgs; [
    uv
    stdenv.cc.cc.lib
  ];

  shellHook = ''
    export LD_LIBRARY_PATH="${pkgs.stdenv.cc.cc.lib}/lib''${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
  '';
}