import streamlit as st
import pandas as pd

from cert_file import CertFileError, PrivateKeyError, check_file, file_report
from layout import panel_title, section


def render_file_check():
    section(
        "file", "07", "Certificate file inspection",
        "Check public certificate files offline for expiry, signature strength, public key size and self-signing. "
        "Use a live domain scan when you also need hostname matching and certificate-chain trust.",
    )

    st.markdown(
        '<div class="file-brief"><div class="file-brief-copy">'
        '<div class="section-kicker">OFFLINE CHECK / PUBLIC CERTIFICATES</div>'
        '<div class="file-brief-title">A closer look at the certificate itself.</div>'
        '<p>Files stay in memory during inspection. Private keys are refused, and nothing is added to your watchlist.</p>'
        '</div><div class="file-check-list">'
        '<div><b>01</b><span>Validity dates</span></div>'
        '<div><b>02</b><span>Signature algorithm</span></div>'
        '<div><b>03</b><span>Public key strength</span></div>'
        '<div><b>04</b><span>Self-signed status</span></div>'
        '</div></div>',
        unsafe_allow_html=True,
    )

    with st.container(key="panel_file"):
        panel_title("", "Choose certificate files")
        uploads = st.file_uploader(
            "Public certificate files",
            type=["crt", "pem", "cer", "der"],
            accept_multiple_files=True,
            help="Upload one or more public certificates. Each file is limited to 1 MB; a file may contain up to 10 certificates.",
            max_upload_size=1,
        )
        st.caption(
            "Accepted: .crt, .pem, .cer and .der · 1 MB per file · up to 10 certificates per file. "
            "Private keys (.key, .pfx, .p12) and ZIP files are refused."
        )

    found = []
    for upload in uploads:
        try:
            for info in check_file(upload.name, upload.getvalue()):
                found.append((upload.name, info))
        except PrivateKeyError:
            st.error(
                upload.name + " contains a private key, so it was not read. If that key was shared "
                "with anyone, ask your certificate provider to reissue it."
            )
        except CertFileError as error:
            st.warning(upload.name + ": " + str(error))

    if not found:
        st.markdown(
            '<div class="file-empty"><span class="file-empty-mark">◇</span>'
            '<div><b>Inspection results will appear here.</b><br>'
            'Choose a public certificate above to see its validity window, cryptographic details and any findings.</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    critical = sum(info["status"] == "CRITICAL" for _filename, info in found)
    warnings = sum(info["status"] == "WARNINGS" for _filename, info in found)
    healthy = len(found) - critical - warnings
    st.markdown(
        '<div class="file-results-head"><div><div class="section-kicker">INSPECTION COMPLETE</div>'
        '<div class="file-brief-title">' + str(len(found)) + ' certificate' + ("s" if len(found) != 1 else "") + ' checked</div></div>'
        '<div class="file-result-counts"><span><b>' + str(healthy) + '</b> clear</span>'
        '<span><b>' + str(warnings) + '</b> warnings</span><span><b>' + str(critical) + '</b> urgent</span></div></div>',
        unsafe_allow_html=True,
    )
    result_rows = [
        {
            "Certificate": info["label"],
            "Role": info["role"],
            "Security status": info["status"],
            "Days left": info["days_remaining"],
            "Expires": info["expires_on"].date().isoformat(),
            "Public key": info["key_text"],
            "Signature": info["signature_algorithm"],
            "Issuer": info["issuer"],
        }
        for _filename, info in found
    ]
    st.dataframe(
        pd.DataFrame(result_rows),
        hide_index=True,
        use_container_width=True,
        height=min(500, max(180, 38 * (len(result_rows) + 1))),
        column_config={
            "Certificate": st.column_config.TextColumn("Certificate"),
            "Role": st.column_config.TextColumn("Role"),
            "Security status": st.column_config.TextColumn("Security status"),
            "Days left": st.column_config.NumberColumn("Days left", format="%d"),
            "Expires": st.column_config.TextColumn("Expires"),
            "Public key": st.column_config.TextColumn("Public key"),
            "Signature": st.column_config.TextColumn("Signature algorithm"),
            "Issuer": st.column_config.TextColumn("Issuer", width="large"),
        },
    )

    for number, (filename, info) in enumerate(found, start=1):
        report = file_report(filename, info)
        with st.expander(info["label"] + "  ·  " + filename + "  ·  " + info["role"]):
            if info["findings"]:
                for level, finding in info["findings"]:
                    st.warning(level + " · " + finding)
            else:
                st.success("No expiry or cryptographic warnings were found.")
            st.code(report, language=None)
            st.download_button(
                "Download this report",
                data=report,
                file_name="certificate_file_report_" + str(number) + ".txt",
                mime="text/plain",
                key="file_report_" + str(number),
            )
