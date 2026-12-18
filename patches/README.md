# Keep Seven recipe patches

These patches reproduce the Keep Seven recipe changes from the Keep Five base (`12388109087a379253e602ffc6ea97ec53873897`). They change the build recipe, not an already-built ROM or a phone.

From the repository root, apply in order:

```sh
for patch in patches/[0-9][0-9]-*.patch; do
  git apply --check "$patch" && git apply "$patch" || exit 1
done
```

- **00:** Restore Lock Screen Gallery and Xiaomi Calendar.
- **01:** Remove Google Personal Safety from the product image.
- **02:** Omit the two UniView init files while retaining the diagnostic binaries.

Xiaomi Clock and Sound Recorder are unchanged. The current DSU workflow applies equivalent recipe edits itself; do not apply this series and then run the workflow's patch step again.
