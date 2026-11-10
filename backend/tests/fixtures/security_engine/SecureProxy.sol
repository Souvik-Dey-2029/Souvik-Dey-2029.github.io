// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract Initializable {
    bool private initialized;
}

// NEGATIVE: Reserved storage gap declared
contract SecureProxy is Initializable {
    uint256 public value;
    address public admin;

    uint256[50] private __gap;
}
