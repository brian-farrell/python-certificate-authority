"""
Python Certificate Authority (PyCertAuth)

A comprehensive Python library for creating and managing a Certificate Authority (CA),
issuing certificates, and handling certificate lifecycle management.

This library provides functionality for:
- Creating and managing a Certificate Authority (CA)
- Issuing server, client, and sub-CA certificates
- Supporting Subject Alternative Names (DNS, IP, Email)
- Certificate revocation and CRL generation
- PKCS12 and JKS export support
- Customizable key usage and extended key usage
- Path length constraints for CA certificates
- Certificate renewal
- Comprehensive certificate store with persistence

Example:
    >>> from pycertauth import CertificateAuthority
    >>> from pycertauth.models.certificate import CertificateRequest
    >>>
    >>> # Create and initialize a CA
    >>> ca = CertificateAuthority("ca_files")
    >>> await ca.initialize(
    ...     common_name="My Root CA",
    ...     country="US",
    ...     organization="My Company"
    ... )
    >>>
    >>> # Issue a server certificate
    >>> request = CertificateRequest(
    ...     common_name="server.example.com",
    ...     country="US",
    ...     organization="My Company",
    ...     san_dns_names=["server.example.com", "*.server.example.com"]
    ... )
    >>>
    >>> cert = await ca.issue_certificate(request, cert_type="server")
"""

import argparse
import asyncio
import json
import logging
import os
from typing import List, Optional

from cryptography import x509
from cryptography.x509 import ReasonFlags
from cryptography.hazmat.primitives import serialization

from .ca import CertificateAuthority
from .constants import ExtendedKeyUsage, SAFE_CURVES
from .exceptions import VowError, ExitCode
from .models.certificate import Certificate, CertificateRequest
from .models.store import CertificateStore


__all__ = [
    "CertificateAuthority",
    "Certificate",
    "CertificateRequest",
    "CertificateStore",
    "ExtendedKeyUsage",
]


@dataclass
class VowArgs(argparse.Namespace):
    """
    We use this class to allow us to type hint command line args
    See: https://dnmtechs.com/python-3-typehints-for-argparse-namespace-objects/
    """
    func: Callable[[CertManager, Self], ExitCode] | None = None
    config_file: str = ''
    new_object: str = ''
    show_object: str = ''
    revoke_object: str = ''

    def __iter__(self):
        for field in vow_fields(self):
            yield field.name if getattr(self, field.name) else ''

parser = argparse.ArgumentParser(
    prog='vow',
    argument_default=argparse.SUPPRESS,
    description='vow makes self-signed certs minty fresh.',
    conflict_handler='resolve',
    formatter_class=argparse.RawTextHelpFormatter,
    epilog='\n \n',
)


_ = parser.add_argument(
    '-c', '--config-file',
    action='store',
    default='',
    dest='config_file',
    help='path to config file',
)


_ = parser.add_argument(
    '-d', '--ca-dir',
    action='store',
    default='ca',
    dest='config_file',
    help='directory for CA files',
)


_ = parser.add_argument(
    '-v', '--verbose',
    action='store',
    default='ca',
    dest='config_file',
    help='directory for CA files',
)


# Add subparser below for each vow command
subparsers = parser.add_subparsers(
    title='vow commands',
)


parser_crl = subparsers.add_parser(
    'crl',
    help='certificate revocation list'
)


parser_export = subparsers.add_parser(
    'export',
    help='export shit'
)


parser_init = subparsers.add_parser(
    'init',
    help='initialize a new certificate authority'
)

_ = parser_init.add_argument(
    "--common-name",
    required=True,
    help="CA certificate common name",
)


_ = parser_init.add_argument(
    "--country",
    help="Two-letter country code",
)


_ = parser_init.add_argument(
    "--state",
    help="State or province name",
)


_ = parser_init.add_argument(
    "--locality",
    help="Locality name",
)


_ = parser_init.add_argument(
    "--org",
    help="Organization name",
)


_ = parser_init.add_argument(
    "--org-unit",
    help="Organizational unit name",
)


_ = parser_init.add_argument(
    "--key-type",
    type=click.Choice(["rsa", "ec", "ed25519", "ed448"]),
    default="rsa",
    help="Key type to use",
    show_default=True,
)


_ = parser_init.add_argument(
    "--key-size",
    type=int,
    default=2048,
    help="Key size (for RSA)",
    show_default=True,
)


_ = parser_init.add_argument(
    "--curve",
    help="Curve name (for EC)",
)


parser_issue = subparsers.add_parser(
    'issue',
    help='issue shit'
)


parser_list = subparsers.add_parser(
    'list',
    help='list shit'
)


parser_renew = subparsers.add_parser(
    'renew',
    help='renew shit'
)


parser_revoke = subparsers.add_parser(
    'revoke',
    help='revoke shit'
)




def main():
    args: VowArgs = parser.parse_args(namespace=VowArgs())

    log_level = logging.DEBUG if args.verbose else logging.INFO

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    logger.info(f"ARGS: {args}")

    if args.func:
        cmd = ' '.join(arg for arg in sys.argv)
        logger.info(f"VOW COMMAND: {cmd}")

        try:
            config_data = Config.get_config_data(args.config_file)
            config = Config(**config_data)  # pyright: ignore[reportArgumentType]
        except VowError as e:
            logger.error(e)
            sys.exit(e.exit_code)

        try:
            manager = CertManager(config)
            result = asyncio.run(args.func(*args, **kwargs))
        except VowError as e:
            logger.error(e)
            sys.exit(e.exit_code)
        else:
            return result
    else:
        parser.print_help()
        sys.exit(ExitCode.EX_USAGE)
