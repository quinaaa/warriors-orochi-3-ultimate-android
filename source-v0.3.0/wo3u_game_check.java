// SPDX-License-Identifier: GPL-2.0-or-later
// Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
// wo3u-gamecheck (2026-12-23): is the game the player picked damaged? Written by wo3u_launcher.py from
// wo3u_game_check.java as data/session/GameCheck.java. Plain Java (no Android), only reads.
//   .pkg    SHA-256 of the whole PFS image against the digest the package keeps in its own header (0x440). The header
//           (its digest at 0xFE0) and the digest of the image's first part (0x460) are looked at first: a package whose
//           maker did not fill them in cannot be judged that way, then every file in it is read and unpacked instead.
//   folder  the 1.02 game (or the base with its 1.02 update laid over it) against the list of sizes and SHA-256 made
//           from the port maker's own dump (assets/wo3u_files.txt, wo3u_make_manifest.py; no game data in it). Without the
//           list, or for a base that still needs its update: files that cannot be read or hold only zero bytes.
package com.gow3.android.data.session;

import io.github.dezer04.b4s.pkg.PkgException;
import io.github.dezer04.b4s.pkg.PkgFileSystem;
import io.github.dezer04.b4s.pkg.PkgNode;

import java.io.File;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;

public final class GameCheck {
    private static final int CHUNK = 4 << 20;

    private GameCheck() {}

    public interface Progress { void at(long done, long total, String what); }

    public static final class Report {
        /** What is wrong, one line each; empty: nothing found. */
        public final List<String> problems = new ArrayList<>();
        /** How it was checked, for the player. */
        public String summary = "";
        /** The contents were compared with known checksums (not only read). */
        public boolean verified;
        public boolean stopped;

        public String text() {
            final StringBuilder s = new StringBuilder();
            for (int i = 0; i < problems.size() && i < 10; i++) s.append("• ").append(problems.get(i)).append('\n');
            if (problems.size() > 10) s.append("… and ").append(problems.size() - 10).append(" more\n");
            return s.toString();
        }
    }

    private static final class Stopped extends IOException {
        Stopped() { super("stopped"); }
    }

    // ---- .pkg ----

    public static Report pkg(File file, AtomicBoolean stop, Progress progress) throws IOException {
        final Report r = new Report();
        try (RandomAccessFile in = new RandomAccessFile(file, "r")) {
            final byte[] h = new byte[0x1000];
            in.readFully(h);
            final ByteBuffer b = ByteBuffer.wrap(h);
            final long off = b.getLong(0x410), size = b.getLong(0x418), pkgSize = b.getLong(0x430);
            final long first = b.getInt(0x438) & 0xFFFFFFFFL;
            final long length = in.length();
            if (pkgSize > length || off <= 0 || size <= 0 || off + size > length) {
                r.problems.add(String.format(Locale.ROOT, "%s is not complete: %s of %s", file.getName(), mb(length), mb(Math.max(pkgSize, off + size))));
                return r;
            }
            final MessageDigest sha = sha();
            sha.update(h, 0, 0xFE0);
            final boolean header = Arrays.equals(sha.digest(), Arrays.copyOfRange(h, 0xFE0, 0x1000));
            boolean start = false;
            if (header && first > 0 && first <= size && first <= 1 << 24) {
                in.seek(off);
                final byte[] f = new byte[(int) first];
                in.readFully(f);
                start = Arrays.equals(sha.digest(f), Arrays.copyOfRange(h, 0x460, 0x480));
            }
            if (start) {
                in.seek(off);
                final byte[] buf = new byte[CHUNK];
                long done = 0;
                while (done < size) {
                    if (stop.get()) throw new Stopped();
                    final int n = in.read(buf, 0, (int) Math.min(buf.length, size - done));
                    if (n <= 0) throw new IOException("read stopped at " + mb(done));
                    sha.update(buf, 0, n);
                    done += n;
                    progress.at(done, size, file.getName());
                }
                r.verified = true;
                if (Arrays.equals(sha.digest(), Arrays.copyOfRange(h, 0x440, 0x460))) {
                    r.summary = "The .pkg matches its own checksum (" + mb(size) + ").";
                } else {
                    r.problems.add(file.getName() + ": the contents don't match the package's own checksum");
                }
                return r;
            }
        } catch (Stopped e) {
            r.stopped = true;
            return r;
        } catch (IOException e) {
            r.problems.add(file.getName() + ": can't be read to the end (" + e.getMessage() + ")");
            return r;
        }
        return pkgFiles(file, stop, progress, r);
    }

    /** No usable checksum in the package: read and unpack every file in it. */
    private static Report pkgFiles(File file, AtomicBoolean stop, Progress progress, Report r) throws IOException {
        int count = 0;
        try (PkgFileSystem fs = PkgFileSystem.open(file)) {
            final List<PkgNode> files = fs.allFiles();
            long total = 0, done = 0;
            for (PkgNode n : files) total += n.size();
            final byte[] buf = new byte[CHUNK];
            for (PkgNode n : files) {
                try {
                    for (long pos = 0; pos < n.size(); ) {
                        if (stop.get()) { r.stopped = true; return r; }
                        final int got = fs.read(n, pos, buf, 0, buf.length);
                        if (got <= 0) throw new IOException("ends too early");
                        pos += got;
                        progress.at(done + pos, total, n.path());
                    }
                    count++;
                } catch (IOException e) {
                    r.problems.add(n.path() + ": " + e.getMessage());
                }
                done += n.size();
            }
        } catch (PkgException e) {
            if (e.kind != PkgException.Kind.CORRUPT) throw e;
            r.problems.add(e.getMessage());
        }
        r.summary = "This .pkg has no usable checksum; all " + count + " files in it could be read.";
        return r;
    }

    // ---- folder ----

    /**
     * {@code update} may be null. {@code list}: "sha256 size path" lines, or null. {@code complete}: this is the whole
     * 1.02 game, so the list applies.
     */
    public static Report folder(File game, File update, String list, boolean complete, AtomicBoolean stop, Progress progress) {
        final Report r = new Report();
        final Map<String, File> files = new HashMap<>();
        collect(game, "", files, 0);
        if (update != null) collect(update, "", files, 0);
        try {
            if (complete && list != null) againstList(files, list, r, stop, progress);
            else readable(files, complete, r, stop, progress);
        } catch (Stopped e) {
            r.stopped = true;
        }
        return r;
    }

    private static void collect(File dir, String at, Map<String, File> out, int depth) {
        final File[] kids = dir.listFiles();
        if (kids == null || depth > 32) return;
        for (File k : kids) {
            final String path = at + k.getName();
            if (k.isDirectory()) collect(k, path + "/", out, depth + 1);
            else out.put(path.toLowerCase(Locale.ROOT), k);
        }
    }

    private static void againstList(Map<String, File> files, String list, Report r, AtomicBoolean stop, Progress progress) throws Stopped {
        final List<String[]> want = new ArrayList<>();
        long total = 0, done = 0;
        for (String line : list.split("\n")) {
            line = line.trim();
            if (line.isEmpty() || line.startsWith("#")) continue;
            final String[] p = line.split(" ", 3);
            if (p.length != 3 || p[0].length() != 64) continue;
            want.add(p);
            total += Long.parseLong(p[1]);
        }
        final MessageDigest sha = sha();
        final byte[] buf = new byte[CHUNK];
        for (String[] p : want) {
            final long size = Long.parseLong(p[1]);
            final File f = files.get(p[2].toLowerCase(Locale.ROOT));
            if (f == null) {
                r.problems.add(p[2] + ": missing");
            } else if (f.length() != size) {
                r.problems.add(p[2] + ": " + mb(f.length()) + " instead of " + mb(size) + (f.length() < size ? " (not copied completely)" : ""));
            } else {
                sha.reset();
                try (RandomAccessFile in = new RandomAccessFile(f, "r")) {
                    long pos = 0;
                    for (int n; (n = in.read(buf)) > 0; ) {
                        if (stop.get()) throw new Stopped();
                        sha.update(buf, 0, n);
                        pos += n;
                        progress.at(done + pos, total, p[2]);
                    }
                    if (!hex(sha.digest()).equals(p[0])) r.problems.add(p[2] + ": the contents are damaged or changed");
                } catch (Stopped e) {
                    throw e;
                } catch (IOException e) {
                    r.problems.add(p[2] + ": can't be read (" + e.getMessage() + ")");
                }
            }
            done += size;
        }
        r.verified = true;
        r.summary = "All " + want.size() + " game files match the known good 1.02 list.";
    }

    /** Reads the files: whole ones, or (a base before its update) the start, the end and 14 places between. */
    private static void readable(Map<String, File> files, boolean whole, Report r, AtomicBoolean stop, Progress progress) throws Stopped {
        final List<String> names = new ArrayList<>(files.keySet());
        java.util.Collections.sort(names);
        long total = 0, done = 0;
        for (String n : names) total += files.get(n).length();
        final byte[] buf = new byte[whole ? CHUNK : 64 << 10];
        for (String n : names) {
            final File f = files.get(n);
            final long size = f.length();
            try (RandomAccessFile in = new RandomAccessFile(f, "r")) {
                boolean zero = size > 0;
                final long step = whole ? buf.length : Math.max(buf.length, (size - buf.length) / 15);
                for (long pos = 0; pos < size; pos += step) {
                    if (stop.get()) throw new Stopped();
                    in.seek(pos);
                    final int len = (int) Math.min(buf.length, size - pos);
                    in.readFully(buf, 0, len);
                    for (int i = 0; zero && i < len; i++) if (buf[i] != 0) zero = false;
                    progress.at(done + Math.min(size, pos + step), total, n);
                }
                if (zero && size >= 4096) r.problems.add(n + ": holds only zero bytes (" + mb(size) + ")");
                else if (size == 0 && n.equals("eboot.bin")) r.problems.add(n + ": is empty");
            } catch (Stopped e) {
                throw e;
            } catch (IOException e) {
                r.problems.add(n + ": can't be read (" + e.getMessage() + ")");
            }
            done += size;
        }
        r.summary = whole ? "All " + names.size() + " files could be read (this build has no list to compare them with)."
                : "Quick check of " + names.size() + " files: readable. They are compared in full when update 01.02 is added.";
    }

    // ---- helpers ----

    static String mb(long bytes) {
        return bytes >= 1L << 30 ? String.format(Locale.ROOT, "%.2f GB", bytes / 1073741824.0)
                : bytes >= 1L << 20 ? String.format(Locale.ROOT, "%.1f MB", bytes / 1048576.0) : bytes + " bytes";
    }

    private static MessageDigest sha() {
        try {
            return MessageDigest.getInstance("SHA-256");
        } catch (java.security.NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    private static String hex(byte[] d) {
        final StringBuilder s = new StringBuilder(d.length * 2);
        for (byte x : d) s.append(Character.forDigit((x >> 4) & 15, 16)).append(Character.forDigit(x & 15, 16));
        return s.toString();
    }
}
