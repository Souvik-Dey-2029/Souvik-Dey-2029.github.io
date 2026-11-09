// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract Initializable {
    bool private initialized;
}

// POSITIVE: Missing storage gap in upgradeable base contract
contract VulnerableProxy is Initializable {
    uint256 public value;
    address public admin;
}
