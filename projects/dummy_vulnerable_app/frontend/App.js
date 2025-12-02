import React from 'react';
import { useQuery, gql } from '@apollo/client';

const GET_USER = gql`
  query GetUser($id: ID!) {
    getUser(id: $id) {
      username
    }
  }
`;

function UserProfile({ id }) {
    const { loading, error, data } = useQuery(GET_USER, { variables: { id } });

    if (loading) return <p>Loading...</p>;
    if (error) return <p>Error :(</p>;

    const bio = new URLSearchParams(window.location.search).get('bio');

    return (
        <div>
            <h1>{data.getUser.username}</h1>
            <div setInnerHTML={{ __html: bio }} />
        </div>
    );
}

export default UserProfile;
